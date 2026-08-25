# Changelog

All notable changes to the MinuteMail Python SDK are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] — 2026-08-25

### Added

- `update_identity` — partial updates via `PATCH /v1/identities/{id}`:
  profile fields, `is_active` (activate/deactivate), `email_verified`, and
  `claims` (replaced wholesale when provided).
- `create_identity` accepts `email_verified` and `claims`.

### Changed

- Identity `email_verified` now drives the `email_verified` claim in ID
  tokens, userinfo, and `/user/emails` responses issued by the mock IdP
  (previously always `true`); custom claims are merged into issued ID tokens
  and userinfo. Reserved claim names are rejected by the API.

## [1.1.1] — 2026-08-24

### Fixed

- `create_mail` (now `inject_mail`) always sends `multipart/form-data`, even with
  no attachments — the gateway rejects non-multipart bodies with a 400.

### Changed

- Renamed `create_mail` to `inject_mail` to match the gateway's `mails.inject`
  operation. `create_mail` remains as a deprecated alias.
- Corrected README: `health()` returns `{ok: true}`, `ready()` returns
  `{ready: true}`.

## [1.1.0] — 2026-08-14

### Added

- Custom domain management: `list_domains`, `create_domain`, `verify_domain`, `delete_domain`.
- Team members: `list_members`, `create_member`, `get_member`, `delete_member`, `delete_all_members`.
- Invitations: `list_invitations`, `create_invitation`, `delete_invitation`.
- OAuth clients: `list_oauth_clients`, `create_oauth_client`, `get_oauth_client`, `delete_oauth_client`, `rotate_oauth_client_secret`.
- Mock identities: `list_identities`, `create_identity`, `get_identity`, `delete_identity`.
- Mail creation: `create_mail` with multipart/form-data attachments.
- Attachment creation: `create_attachment`.
- `list_mailboxes` address/owner filtering.
- Scope constants on `MinuteMailClient` for typed key creation.

### Changed

- Default `base_url` moved from `minutemail.cc` to `minutemail.co`.
- `create_mailbox` `expires_in` is an integer number of minutes (1–60).

## [1.0.0] — 2026-06

Initial stable release.

### Included

- Mailbox CRUD, archived-mailbox lifecycle, mail and attachment access.
- API key management with scoped keys.
- `TransportError` / `APIError` exception model.
