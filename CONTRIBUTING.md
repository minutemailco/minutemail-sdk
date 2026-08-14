# Contributing to the MinuteMail Python SDK

Thanks for your interest in contributing!

## Development setup

```bash
git clone https://github.com/minutemailco/minutemail-sdk.git
cd minutemail-sdk
python3 -m venv venv && source venv/bin/activate
pip install -e .
```

The SDK is intentionally dependency-light (`requests` only) — please keep it that way.

## Making changes

1. Create a branch for your change.
2. Keep the public surface consistent: every endpoint method returns plain
   `dict`/`list` data, raises `APIError` on non-2xx, and `TransportError` on
   network failures. Follow the docstring style in `src/minutemail/client.py`.
3. Verify against a running MinuteMail gateway:

   ```python
   from minutemail import MinuteMailClient
   client = MinuteMailClient(api_key="...", base_url="http://localhost:8080")
   print(client.health())
   ```

4. Update `README.md` (method reference) and `CHANGELOG.md` for any API change.

## Commit style

Imperative mood, e.g. `Add verify_domain method`. Reference the API route
you are wrapping when relevant.

## Pull requests

- One logical change per PR.
- Describe what changed, why, and how you tested it.
- PRs are reviewed by the MinuteMail team.

## Reporting issues

Open a [GitHub issue](https://github.com/minutemailco/minutemail-sdk/issues)
with: the SDK version, Python version, a minimal reproduction, and the
`APIError.status_code` / `error` if applicable. **Never include a real API key**
in an issue.

## Security

Report vulnerabilities privately to `engineering@minutemail.co` — do not open
a public issue for security problems.

## License

By contributing, you agree your contributions are licensed under the MIT
License (see [LICENSE](LICENSE)).
