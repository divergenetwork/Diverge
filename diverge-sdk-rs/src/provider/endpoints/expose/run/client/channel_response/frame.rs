//! What a client's channel response frame carries on the provider's
//! half of a request.

/// One frame of the response the connector gives a forwarded request:
/// exactly one `Head`, then zero or more `Body`; or one `Error` alone.
/// The form is the frontend's own
/// [`output`](crate::shared::containers::frontend::output), unchanged.
pub type Frame<'a> = crate::shared::containers::frontend::output::Frame<'a>;
