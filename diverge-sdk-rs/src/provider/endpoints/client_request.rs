//! Every request a client can open a scope with.

use std::convert::Infallible;
use std::fmt;

use super::{capacity, containers, daemons, expose, images, info, volumes};
use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// The payload of a
/// [`Request`](crate::wire::frame::client::ClientFrame::Request).
///
/// One variant per scope, in tag order, plus
/// [`Invalid`](Self::Invalid). This is the only place the tag values
/// meet: each request states its own in its own module, and nothing
/// else can see all of them at once — so this is what the table in
/// [`endpoints`](super) is a table OF.
///
/// # Decoding cannot fail
///
/// There is no error type. A payload this does not understand — an
/// unknown tag, a body that will not parse, no bytes at all — becomes
/// [`Invalid`](Self::Invalid) rather than a failure, so a server
/// always has a request to answer and a malformed one is a scope like
/// any other.
///
/// The alternative was refusing to decode, which would leave a server
/// holding bytes it could not name and no scope to complain in. The
/// only thing left would be closing the connection, which punishes a
/// client's whole session for one bad frame.
#[derive(Debug, Clone, PartialEq)]
pub enum ClientRequest<'a> {
    /// Tag `0`. Run an agent in a container.
    ContainersAgentsRun(containers::agents::run::client::request::Frame),
    /// Tag `1`. Run a tool server in a container.
    ContainersToolsRun(containers::tools::run::client::request::Frame),
    /// Tag `2`. Serve a subtree of a running container live.
    ContainersFuseServe(containers::fuse_serve::client::request::Frame),
    /// Tag `3`. List the volumes a provider offers.
    VolumesList(volumes::list::client::request::Frame),
    /// Tag `4`. Examine one of them.
    VolumesStat(volumes::stat::client::request::Frame),
    /// Tag `5`. Read one file out of one.
    VolumesRead(volumes::read::client::request::Frame),
    /// Tag `6`. Write one file into one.
    VolumesWrite(volumes::write::client::request::Frame),
    /// Tag `7`. See what one holds.
    VolumesFiletree(volumes::filetree::client::request::Frame),
    /// Tag `8`. Serve one's files live.
    VolumesFuseServe(volumes::fuse_serve::client::request::Frame),
    /// Tag `9`. Ask how large a volume may be made.
    VolumesCreateCapacity(volumes::create_capacity::client::request::Frame),
    /// Tag `10`. Make a volume.
    VolumesCreate(volumes::create::client::request::Frame),
    /// Tag `11`. Ask how far one may grow.
    VolumesEditCapacity(volumes::edit_capacity::client::request::Frame),
    /// Tag `12`. Change how much one reserves, or whether it keeps
    /// what is written into it.
    VolumesEdit(volumes::edit::client::request::Frame),
    /// Tag `13`. Destroy one.
    VolumesDelete(volumes::delete::client::request::Frame),
    /// Tag `14`. List the images in the caller's Store.
    ImagesList(images::list::client::request::Frame),
    /// Tag `15`. Examine one of them.
    ImagesStat(images::stat::client::request::Frame),
    /// Tag `16`. Build one.
    ImagesBuild(images::build::client::request::Frame),
    /// Tag `17`. Push one, without building it.
    ImagesPush(images::push::client::request::Frame),
    /// Tag `18`. Make one of the platforms of several.
    ImagesMerge(images::merge::client::request::Frame),
    /// Tag `19`. Send one to a registry.
    ImagesPublish(images::publish::client::request::Frame),
    /// Tag `20`. Destroy one.
    ImagesDelete(images::delete::client::request::Frame),
    /// Tag `21`. Ask whether one image can be supplied, and pull its
    /// manifests, its blobs and its proof.
    ImagesRead(images::read::client::request::Frame),
    /// Tag `22`. Ask what the provider is, and what it does.
    Info(info::client::request::Frame),
    /// Tag `23`. Ask how much the caller may still use.
    Capacity(capacity::client::request::Frame),
    /// Tag `24`. Accept connections from other daemons.
    DaemonsAccept(daemons::accept::client::request::Frame),
    /// Tag `25`. Connect to another daemon.
    DaemonsConnect(daemons::connect::client::request::Frame),
    /// Tag `26`. Ask which connected identities are announced.
    DaemonsList(daemons::list::client::request::Frame),
    /// Tag `27`. Listen for the messages sent to the caller.
    DaemonsListen(daemons::listen::client::request::Frame),
    /// Tag `28`. Send one message to one identity.
    DaemonsMessage(daemons::message::client::request::Frame<'a>),
    /// Tag `29`. Announce the caller to the provider's daemons list.
    DaemonsAnnounce(daemons::announce::client::request::Frame),
    /// Tag `30`. Ask for the base URL the caller's exposures are
    /// beneath.
    ExposeUrl(expose::url::client::request::Frame),
    /// Tag `31`. Expose one path beneath it.
    ExposeRun(expose::run::client::request::Frame),
    /// Something this version cannot read, kept as it arrived.
    ///
    /// No tag of its own. It is not a request a client sends — it is
    /// what a request BECOMES when a server cannot make one of the
    /// others out of it, so it carries the payload verbatim and
    /// encodes back to exactly those bytes.
    ///
    /// # It is answered, not dropped
    ///
    /// A server finishes the scope over it, with nothing in front:
    /// thirty-three endpoints have thirty-three error vocabularies, and an
    /// invalid request names none of them — where a finish with nothing before
    /// it is already what the wire means by a request that could not
    /// be served, and every executor reads it as its own "unanswered".
    /// Which is the point all the same: a client that sent something
    /// wrong learns so, in the scope it opened, and its other work
    /// carries on.
    ///
    /// # Why it carries no reason
    ///
    /// A server that wants one has the bytes and can ask the specific
    /// request to decode them, which answers precisely: an unknown
    /// tag, a body that would not parse, or nothing at all. Storing a
    /// reason here would mean this type choosing which of thirty-three
    /// error vocabularies to speak, and choosing wrong for thirty-two of
    /// them.
    Invalid(&'a [u8]),
}

impl Encode for ClientRequest<'_> {
    /// Two ways to fail, because thirty-three requests use two encodings
    /// between them — and eleven of the thirty-three use neither: ten have
    /// nothing to encode, and an announce is its text's own bytes.
    type Error = ClientRequestEncodeError;

    fn encode(
        &self,
        out: &mut Writer<'_>,
    ) -> Result<(), ClientRequestEncodeError> {
        match self {
            ClientRequest::ContainersAgentsRun(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Json)
            }
            ClientRequest::ContainersToolsRun(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Json)
            }
            ClientRequest::ContainersFuseServe(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Json)
            }
            ClientRequest::VolumesList(frame) => {
                // Its error is `Infallible`, and an empty match on one
                // is how you say so: there is no value to handle.
                frame.encode(out).map_err(|error| match error {})
            }
            ClientRequest::VolumesStat(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::VolumesRead(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::VolumesWrite(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::VolumesFiletree(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::VolumesFuseServe(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::VolumesCreateCapacity(frame) => {
                // Its error is `Infallible`, and an empty match on one
                // is how you say so: there is no value to handle.
                frame.encode(out).map_err(|error| match error {})
            }
            ClientRequest::VolumesCreate(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::VolumesEditCapacity(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::VolumesEdit(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::VolumesDelete(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::ImagesList(frame) => {
                // Its error is `Infallible`, and an empty match on one
                // is how you say so: there is no value to handle.
                frame.encode(out).map_err(|error| match error {})
            }
            ClientRequest::ImagesStat(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::ImagesBuild(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::ImagesPush(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Json)
            }
            ClientRequest::ImagesMerge(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::ImagesPublish(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::ImagesDelete(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::ImagesRead(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Json)
            }
            ClientRequest::Info(frame) => {
                // Its error is `Infallible`, and an empty match on one
                // is how you say so: there is no value to handle.
                frame.encode(out).map_err(|error| match error {})
            }
            ClientRequest::Capacity(frame) => frame.encode(out).map_err(|error| match error {}),
            ClientRequest::DaemonsAccept(frame) => frame.encode(out).map_err(|error| match error {}),
            ClientRequest::DaemonsConnect(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Json)
            }
            ClientRequest::DaemonsList(frame) => frame.encode(out).map_err(|error| match error {}),
            ClientRequest::DaemonsListen(frame) => frame.encode(out).map_err(|error| match error {}),
            ClientRequest::DaemonsMessage(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Postcard)
            }
            ClientRequest::DaemonsAnnounce(frame) => frame.encode(out).map_err(|error| match error {}),
            ClientRequest::ExposeUrl(frame) => frame.encode(out).map_err(|error| match error {}),
            ClientRequest::ExposeRun(frame) => {
                frame.encode(out).map_err(ClientRequestEncodeError::Json)
            }
            ClientRequest::Invalid(bytes) => {
                out.extend_from_slice(bytes);
                Ok(())
            }
        }
    }
}

/// Dispatch on the tag, and fall back to
/// [`Invalid`](ClientRequest::Invalid) rather than refusing.
///
/// Each request is handed the WHOLE payload, tag included, because
/// each checks its own tag — this reads the byte to choose a decoder
/// and does not strip it.
impl<'a> Decode<'a> for ClientRequest<'a> {
    /// [`Infallible`]: a payload that cannot be read is a request all
    /// the same.
    type Error = Infallible;

    fn decode(bytes: &'a [u8]) -> Result<Self, Infallible> {
        let Some(tag) = bytes.first() else {
            return Ok(ClientRequest::Invalid(bytes));
        };
        let request = match *tag {
            0 => containers::agents::run::client::request::Frame::decode(bytes)
                .map(ClientRequest::ContainersAgentsRun)
                .ok(),
            1 => containers::tools::run::client::request::Frame::decode(bytes)
                .map(ClientRequest::ContainersToolsRun)
                .ok(),
            2 => containers::fuse_serve::client::request::Frame::decode(bytes)
                .map(ClientRequest::ContainersFuseServe)
                .ok(),
            3 => volumes::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesList)
                .ok(),
            4 => volumes::stat::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesStat)
                .ok(),
            5 => volumes::read::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesRead)
                .ok(),
            6 => volumes::write::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesWrite)
                .ok(),
            7 => volumes::filetree::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesFiletree)
                .ok(),
            8 => volumes::fuse_serve::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesFuseServe)
                .ok(),
            9 => volumes::create_capacity::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesCreateCapacity)
                .ok(),
            10 => volumes::create::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesCreate)
                .ok(),
            11 => volumes::edit_capacity::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesEditCapacity)
                .ok(),
            12 => volumes::edit::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesEdit)
                .ok(),
            13 => volumes::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::VolumesDelete)
                .ok(),
            14 => images::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesList)
                .ok(),
            15 => images::stat::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesStat)
                .ok(),
            16 => images::build::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesBuild)
                .ok(),
            17 => images::push::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesPush)
                .ok(),
            18 => images::merge::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesMerge)
                .ok(),
            19 => images::publish::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesPublish)
                .ok(),
            20 => images::delete::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesDelete)
                .ok(),
            21 => images::read::client::request::Frame::decode(bytes)
                .map(ClientRequest::ImagesRead)
                .ok(),
            22 => info::client::request::Frame::decode(bytes)
                .map(ClientRequest::Info)
                .ok(),
            23 => capacity::client::request::Frame::decode(bytes)
                .map(ClientRequest::Capacity)
                .ok(),
            24 => daemons::accept::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsAccept)
                .ok(),
            25 => daemons::connect::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsConnect)
                .ok(),
            26 => daemons::list::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsList)
                .ok(),
            27 => daemons::listen::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsListen)
                .ok(),
            28 => daemons::message::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsMessage)
                .ok(),
            29 => daemons::announce::client::request::Frame::decode(bytes)
                .map(ClientRequest::DaemonsAnnounce)
                .ok(),
            30 => expose::url::client::request::Frame::decode(bytes)
                .map(ClientRequest::ExposeUrl)
                .ok(),
            31 => expose::run::client::request::Frame::decode(bytes)
                .map(ClientRequest::ExposeRun)
                .ok(),
            _ => None,
        };
        Ok(request.unwrap_or(ClientRequest::Invalid(bytes)))
    }
}

/// A request that could not be written.
///
/// Named for the encoding rather than for the request, because
/// twenty-two requests share two of them and a variant per request
/// would be twenty-two names that mean the same failure — twenty-two,
/// because the other eleven use neither.
#[derive(Debug)]
pub enum ClientRequestEncodeError {
    /// A JSON request did not serialize.
    Json(serde_json::Error),
    /// A postcard request did not serialize.
    Postcard(postcard::Error),
}

impl fmt::Display for ClientRequestEncodeError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ClientRequestEncodeError::Json(error) => {
                write!(f, "request did not serialize as json: {error}")
            }
            ClientRequestEncodeError::Postcard(error) => {
                write!(f, "request did not serialize as postcard: {error}")
            }
        }
    }
}

impl std::error::Error for ClientRequestEncodeError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            ClientRequestEncodeError::Json(error) => Some(error),
            ClientRequestEncodeError::Postcard(error) => Some(error),
        }
    }
}

/// What each request says of cancels, by its payload: the table a
/// connection carrying a provider's requests is opened with, at either end
/// — [`Session::new`](crate::wire::server::session::Session::new) and
/// [`Handle::open`](crate::wire::client::handle::Handle::open). See
/// [`cancel`](crate::wire::cancel).
///
/// The rules:
///
/// 1. A request is known by the tag its payload leads with, the one
///    [`ClientRequest`] is decoded by; nothing else of it is read.
/// 2. A request that has a `client::channel_request` says so itself,
///    in the `CANCELS` beside its frame, and this names it.
/// 3. Every other request — one that answers once, an unknown tag, an
///    empty payload — has nothing that is cancelled.
pub fn cancels(payload: &[u8]) -> crate::wire::cancel::Cancels {
    let Some(tag) = payload.first() else {
        return crate::wire::cancel::Cancels::NONE;
    };
    match *tag {
        0 => containers::agents::run::client::channel_request::CANCELS,
        1 => containers::tools::run::client::channel_request::CANCELS,
        2 => containers::fuse_serve::client::channel_request::CANCELS,
        3 => volumes::list::client::channel_request::CANCELS,
        5 => volumes::read::client::channel_request::CANCELS,
        8 => volumes::fuse_serve::client::channel_request::CANCELS,
        14 => images::list::client::channel_request::CANCELS,
        16 => images::build::client::channel_request::CANCELS,
        17 => images::push::client::channel_request::CANCELS,
        19 => images::publish::client::channel_request::CANCELS,
        21 => images::read::client::channel_request::CANCELS,
        24 => daemons::accept::client::channel_request::CANCELS,
        25 => daemons::connect::client::channel_request::CANCELS,
        26 => daemons::list::client::channel_request::CANCELS,
        27 => daemons::listen::client::channel_request::CANCELS,
        28 => daemons::message::client::channel_request::CANCELS,
        29 => daemons::announce::client::channel_request::CANCELS,
        31 => expose::run::client::channel_request::CANCELS,
        6 => volumes::write::client::channel_request::CANCELS,
        7 => volumes::filetree::client::channel_request::CANCELS,
        _ => crate::wire::cancel::Cancels::NONE,
    }
}
