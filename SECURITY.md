# Security

`slopfree` is a text processing library. It makes no network requests in its default path, and
it never executes the content it reads.

The optional `llm` extra sends text to the endpoint you configure (`OPENAI_API_BASE`) using
your key. Do not pass documents you are not allowed to send there.

To report a vulnerability, open a private security advisory on GitHub rather than a public
issue.
