---
summary: 'Tag 3: the server asks the client to register the container, carrying the run’s id and the tool templates the program declared, verbatim; the client answers with exactly one channel response, deployed or an error, and the channel response finish; the server sends the id only after a deploy, and anything but a deploy is the run’s error.'
---

The server opens this channel when the `Begun` the proxy answered its
begin with carries one or more dependencies: the tool containers the
container's program declared when it was registered, each as a tool
template. The client's answer decides whether the run goes on. What
the client does with a template is not prescribed.

- **When.** After the begin has been answered and before the id is
  sent. Exactly once per run. The server
  opens no registration channel when the
  list of dependencies is empty.
- **The id.** The server mints the run's id before it opens the
  channel, and enters the container among those it runs before it
  asks. The id the request carries is the id the server sends as the response
  after the channel has ended, and no
  other.
- **The request.** The tag byte `3` followed by the run's id and
  the dependencies as JSON.
  [Request](01_Request/) states its form.
- **The response.** Exactly one channel response, deployed
  or an error, and the channel response finish.
  [Response](02_Response/) states the sequence.
- **Verbatim.** The server relays the list as the proxy sent it, and
  reads none of it: not the images, not the arguments. The server
  reads no image's document for a template.
