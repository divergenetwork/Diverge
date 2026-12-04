//! The connectee's half.

use std::net::IpAddr;

use super::exchange::Answered;
use super::frame::{receive, send};
use super::transcript::{Role, Transcript};
use super::{Authenticator, Error, Handshook, thumbprint};
use crate::wire::connection::Connection;
use crate::wire::decode::Decode as _;
use crate::wire::frame::auth::{Answer, Offer, Proof};

/// The handshake, from the end that accepted — see the [rules](super):
///
/// 1. The connector's first frame is read: its one-time X25519 key,
///    its encapsulation key, its identity key and its token.
/// 2. That token is verified by `authenticator`, `address` being the
///    connector's.
/// 3. The connector's identity key is the one its token names: its
///    thumbprint is the token's.
/// 4. This end's token, its key and its signer, from `authenticator`
///    — the one identity it answers as, whatever the connector's
///    issuer.
/// 5. The shared secret is agreed: a one-time X25519 key pair made for
///    this connection, its secret computed with the connector's
///    X25519 key, and a shared secret encapsulated to the connector's
///    encapsulation key. An encapsulation key that is not one, and an
///    X25519 secret that is all zero, end the handshake.
/// 6. The one-time X25519 public key, the ciphertext, the identity
///    key, this end's signature over the transcript, and the token are
///    sent as this end's one handshake frame.
/// 7. The connector's last handshake frame is read: its signature,
///    checked against the connector's identity key, over the
///    transcript.
/// 8. The connection is sealed: what this end sends under the
///    connectee's key, what it receives under the connector's.
///
/// A failure after step 2 accepted the connector is reported to
/// `authenticator` as [`abandon`](Authenticator::abandon)ed. Every
/// failure is the [`Error`], with nothing sent after it: a connector
/// this end does not accept earns no frame, and neither does any
/// connector of an end that has no identity to answer as. The caller
/// drops the connection, and the close is the whole answer.
pub async fn accept(mut connection: Connection, authenticator: &dyn Authenticator, address: IpAddr) -> Result<Handshook, Error> {
    // Step 1.
    let payload = receive(&mut connection).await?;
    let offer = Offer::decode(&payload).map_err(Error::Malformed)?;
    // Step 2.
    let judged = authenticator.verify(offer.token, address).await.map_err(Error::Refused)?;
    // Steps 3 to 7: any failure lets go of what step 2 took.
    let sealed = async {
        if thumbprint(&offer.key) != judged.thumbprint {
            return Err(Error::Key);
        }
        let presented = authenticator.present().await.map_err(Error::Present)?;
        let answered = Answered::new(&offer.exchange, &offer.encapsulation).ok_or(Error::Exchange)?;
        let transcript =
            Transcript::new(&offer.exchange, &offer.encapsulation, &answered.exchange, &answered.ciphertext, offer.token, &presented.token);
        let signature = presented.signer.sign(&transcript.signed(Role::Connectee));
        let answer =
            Answer { exchange: answered.exchange, ciphertext: answered.ciphertext, key: presented.key, signature, token: &presented.token };
        send(&mut connection, &answer).await?;
        let payload = receive(&mut connection).await?;
        let proof = Proof::decode(&payload).map_err(Error::Malformed)?;
        if !transcript.proven(Role::Connector, &offer.key, &proof.signature) {
            return Err(Error::Signature);
        }
        Ok(transcript.seals(&answered.shared))
    }
    .await;
    match sealed {
        // Step 8.
        Ok((connector, connectee)) => Ok(Handshook { connection: connection.sealed(connectee, connector), peer: judged.peer }),
        Err(error) => {
            authenticator.abandon(&judged.peer).await;
            Err(error)
        }
    }
}
