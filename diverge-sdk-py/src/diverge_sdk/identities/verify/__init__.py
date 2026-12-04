"""Verifying another end's token, against its issuer's keys, cached.

`KeySets` is the cache every verification takes: each issuer's key
set, fetched once and held until it expires. `KeySets.verify` judges a
token by it. The rules, the Rust's:

1. **Trust before fetch.** The token's `iss` is read from its payload
   with nothing checked, and the caller's `trusted` must accept it
   before anything is fetched, else `untrusted`. No key set is fetched
   for an issuer the caller does not trust, so no token makes this end
   fetch from a server of the token's choosing.
2. **The header.** The token is a JWS in the compact form, RFC 7515
   3.1, whose header's `alg` is `ML-DSA-87`, RFC 9964, else `algorithm`:
   the one algorithm every key and signature here is. It names a `kid`,
   else `malformed`.
3. **The lookup.** An entry fresh and holding the `kid` is used, and
   nothing is fetched. Else, in the issuer's own turn -- one issuer's
   lock, apart from the others' -- the entry is looked at again, since
   another task may have refreshed it while this one waited, and only
   then fetched and replaced. At most one fetch per issuer runs at
   once.
4. **Fresh.** An entry is fresh until the key set answer's
   `Cache-Control: max-age`, bounded to between a minute and a day, or
   else the cache's own lifetime.
5. **Rotation.** A fresh entry without the `kid` is fetched again --
   unless it was fetched under a minute ago, so that a run of made-up
   `kid`s cannot make this end fetch on every token. A `kid` still
   lacking is `unknown_key`.
6. **The fetch.** The issuer's discovery document, which must name the
   issuer exactly and a `jwks_uri`; then that key set. A failure is
   `fetch`, and the entry is left as it was -- an expired one is never
   used.
7. **The check.** The token is an access token that is a JWT, as RFC
   9068 lays one out, bound to a key as RFC 9449 binds one. The `kid`'s
   key is an ML-DSA-87 key as RFC 9964 lays one out in a key set --
   `kty` `AKP`, `alg` `ML-DSA-87`, and `pub` its 2592 bytes as unpadded
   base64url -- and the signature, 4627 bytes as unpadded base64url, is
   that key's over the header and the payload as they were sent, joined
   by a `.`: FIPS 204 Algorithm 3, pure, with the empty context. `iss`
   must be the issuer the keys are, `exp` must not have passed, give or
   take a minute, and `aud` -- a string, or an array of them -- must
   hold the `audience` asked, where one is. `exp`, `iss` and `sub` are
   required, and `aud` where an audience is asked. Any failure is
   `invalid`. The header's `typ` is not read: not every issuer sets it,
   and what makes a token presentable is rule 8.
8. **The key.** The token's `cnf` claim, RFC 7800, carries `jkt`: the
   RFC 7638 SHA-256 thumbprint of the key the token is bound to,
   thirty-two bytes as unpadded base64url, RFC 9449 §6.1. A token
   without one is `unbound`.
9. **The answer** is `Verified`: the token's issuer, subject and
   expiry, and the thumbprint it names.
"""

from .error import *
from .key_sets import *
from .verified import *
