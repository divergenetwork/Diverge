//! What a server's channel response frame carries on the connector's
//! half of a request.

/// One frame of the body of a forwarded request: zero or more `Body`,
/// then one `End`. The form is the frontend's own
/// [`input`](crate::shared::containers::frontend::input), unchanged,
/// and the provider never sends its `Cancel`: a finish of the channel
/// that no `End` precedes is the caller gone.
pub type Frame<'a> = crate::shared::containers::frontend::input::Input<'a>;
