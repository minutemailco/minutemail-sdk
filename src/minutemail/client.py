import base64
from typing import Any, Dict, List, Optional, Sequence, Tuple

import requests

from .errors import APIError, MinuteMailError, TransportError


class MinuteMailClient:
    """Client for the MinuteMail public API gateway."""

    # API key scopes
    SCOPE_ALL = "*"
    SCOPE_MAILBOXES_READ = "mailboxes:read"
    SCOPE_MAILBOXES_WRITE = "mailboxes:write"
    SCOPE_DOMAINS_READ = "domains:read"
    SCOPE_DOMAINS_WRITE = "domains:write"
    SCOPE_TEAM_READ = "team:read"
    SCOPE_TEAM_WRITE = "team:write"
    SCOPE_IDENTITIES_READ = "identities:read"
    SCOPE_IDENTITIES_WRITE = "identities:write"

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.minutemail.co",
        timeout: float = 10.0,
        session: Optional[requests.Session] = None,
    ) -> None:
        """
        Create a client.

        Args:
            api_key: Tenant-scoped API key used for the Authorization header.
            base_url: Gateway origin (without the `/v1` prefix).
            timeout: Per-request timeout in seconds.
            session: Optional requests.Session to reuse connections.
        """
        if not api_key:
            raise MinuteMailError("api_key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()

    # --- Mailboxes ---

    def list_mailboxes(
        self, *, address: Optional[str] = None, owner: Optional[str] = None
    ) -> Dict[str, Any]:
        """Return `{"items":[...]}` of active mailboxes.
        
        Args:
            address: Optional filter by exact email address.
            owner: Optional filter by owner user ID.
        """
        params = {}
        if address:
            params["address"] = address
        if owner:
            params["owner"] = owner
        return self._request("GET", "/v1/mailboxes", params=params)

    def create_mailbox(
        self,
        *,
        domain: str,
        expires_in: Optional[int] = None,
        recoverable: Optional[bool] = None,
        tag: Optional[str] = None,
        owner: Optional[str] = None,
        no_expiration: bool = False,
    ) -> Dict[str, Any]:
        """Create a mailbox.
        
        Args:
            domain: Domain for the mailbox (e.g., 'minutemail.cc').
            expires_in: Mailbox lifetime in minutes (1-60).
            recoverable: Archive mailbox when it expires (allows reactivation later).
            tag: Tag for organizing archived mailboxes (required if recoverable=true).
            owner: Owner user ID for the mailbox.
            no_expiration: If True, mailbox never expires.
        """
        if recoverable:
            cleaned_tag = (tag or "").strip()
            if not cleaned_tag:
                raise MinuteMailError("tag is required when recoverable is true")
            tag = cleaned_tag
        payload: Dict[str, Any] = {"domain": domain}
        if expires_in is not None:
            payload["expiresIn"] = expires_in
        if recoverable is not None:
            payload["recoverable"] = recoverable
        if tag:
            payload["tag"] = tag
        if owner is not None:
            payload["owner"] = owner
        if no_expiration:
            payload["noExpiration"] = True
        return self._request("POST", "/v1/mailboxes", json=payload, ok_status=(201,))

    def get_mailbox(self, mailbox_id: str) -> Dict[str, Any]:
        """Fetch a mailbox by id."""
        return self._request("GET", f"/v1/mailboxes/{mailbox_id}")

    def delete_mailbox(self, mailbox_id: str) -> None:
        """Delete a single mailbox."""
        self._request("DELETE", f"/v1/mailboxes/{mailbox_id}", ok_status=(204,))

    def delete_mailboxes(self, ids: List[str]) -> None:
        """Delete multiple mailboxes in a single request.
        
        Args:
            ids: Array of mailbox identifiers to delete.
            
        Note:
            Recoverable mailboxes will be archived, others will be permanently deleted.
            Operation is atomic - all mailboxes are validated before any deletion occurs.
        """
        if not ids:
            raise MinuteMailError("ids cannot be empty")
        payload = {"ids": ids}
        self._request("DELETE", "/v1/mailboxes", json=payload, ok_status=(204,))

    # --- Archived mailboxes ---

    def list_archived_mailboxes(self) -> Dict[str, Any]:
        """Return `{"items":[...]}` of archived mailboxes."""
        return self._request("GET", "/v1/archived-mailboxes")

    def get_archived_mailbox(self, archived_mailbox_id: str) -> Dict[str, Any]:
        """Fetch an archived mailbox by id."""
        return self._request("GET", f"/v1/archived-mailboxes/{archived_mailbox_id}")

    def reactivate_archived_mailbox(
        self, archived_mailbox_id: str, *, expires_in: Optional[int] = None
    ) -> Dict[str, Any]:
        """Reactivate an archived mailbox.
        
        Args:
            archived_mailbox_id: Archived mailbox identifier.
            expires_in: Lifetime in minutes (1-60) for reactivated mailbox.
        """
        payload: Dict[str, Any] = {}
        if expires_in is not None:
            payload["expiresIn"] = expires_in
        return self._request(
            "POST",
            f"/v1/archived-mailboxes/{archived_mailbox_id}/reactivate",
            json=payload if payload else None,
            ok_status=(201,),
        )

    def delete_archived_mailbox(self, archived_mailbox_id: str) -> None:
        """Delete a single archived mailbox permanently."""
        self._request(
            "DELETE",
            f"/v1/archived-mailboxes/{archived_mailbox_id}",
            ok_status=(204,),
        )

    def delete_archived_mailboxes(self, ids: List[str]) -> None:
        """Permanently delete multiple archived mailboxes in a single request.
        
        Args:
            ids: Array of archived mailbox identifiers to delete.
            
        Note:
            This action cannot be undone.
            Operation is atomic - all are validated before any deletion occurs.
        """
        if not ids:
            raise MinuteMailError("ids cannot be empty")
        payload = {"ids": ids}
        self._request("DELETE", "/v1/archived-mailboxes", json=payload, ok_status=(204,))

    # --- Mails ---
    def list_mails(self, mailbox_id: str) -> Dict[str, Any]:
        """Return `{"items":[...]}` of mails for a mailbox."""
        return self._request("GET", f"/v1/mailboxes/{mailbox_id}/mails")

    def get_mail(self, mailbox_id: str, mail_id: str) -> Dict[str, Any]:
        """Fetch a mail with body and attachment summaries."""
        return self._request("GET", f"/v1/mailboxes/{mailbox_id}/mails/{mail_id}")

    def delete_mail(self, mailbox_id: str, mail_id: str) -> None:
        """Delete a single mail."""
        self._request(
            "DELETE",
            f"/v1/mailboxes/{mailbox_id}/mails/{mail_id}",
            ok_status=(204,),
        )

    def delete_mails(self, mailbox_id: str, ids: List[str]) -> None:
        """Delete multiple mails from a mailbox in a single request.
        
        Args:
            mailbox_id: Mailbox identifier.
            ids: Array of mail identifiers to delete.
            
        Note:
            All attachments associated with the mails are also deleted.
            Operation is atomic - either all mails are deleted or none.
        """
        if not ids:
            raise MinuteMailError("ids cannot be empty")
        payload = {"ids": ids}
        self._request(
            "DELETE",
            f"/v1/mailboxes/{mailbox_id}/mails",
            json=payload,
            ok_status=(204,),
        )

    def inject_mail(
        self,
        mailbox_id: str,
        *,
        sender: str,
        subject: Optional[str] = None,
        body: Optional[str] = None,
        expires_in: Optional[int] = None,
        attachments: Optional[List[Tuple[str, bytes]]] = None,
    ) -> Dict[str, Any]:
        """Inject a simulated inbound mail into a mailbox (multipart/form-data).

        No external mail is sent; use this to simulate inbound mail for flow
        testing (named after the gateway's `mails.inject` operation).

        Args:
            mailbox_id: Mailbox identifier.
            sender: Sender email address.
            subject: Optional mail subject.
            body: Optional plain-text body.
            expires_in: Mail lifetime in minutes.
            attachments: Optional list of (filename, data) tuples.
        """
        path = f"/v1/mailboxes/{mailbox_id}/mails"
        form_fields: Dict[str, Any] = {"sender": sender}
        if subject is not None:
            form_fields["subject"] = subject
        if body is not None:
            form_fields["body"] = body
        if expires_in is not None:
            form_fields["expiresIn"] = expires_in
        # All fields and attachments are sent as multipart parts (a part with
        # a None filename is a plain form field), because the gateway rejects
        # non-multipart bodies even when no files are attached.
        files_list: List[Tuple[str, Any]] = [
            (key, (None, str(value))) for key, value in form_fields.items()
        ]
        for name, data in attachments or []:
            files_list.append((name, data))
        return self._request(
            "POST", path, files=files_list, ok_status=(201,)
        )

    def create_mail(self, mailbox_id: str, **kwargs: Any) -> Dict[str, Any]:
        """Deprecated alias for `inject_mail` (renamed in 1.1.1)."""
        import warnings

        warnings.warn(
            "create_mail is deprecated; use inject_mail",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.inject_mail(mailbox_id, **kwargs)

    # --- Attachments ---

    def list_attachments(self, mailbox_id: str, mail_id: str) -> Dict[str, Any]:
        """Return `{"items":[...]}` of attachments for a mail."""
        return self._request(
            "GET",
            f"/v1/mailboxes/{mailbox_id}/mails/{mail_id}/attachments",
        )

    def get_attachment(
        self, mailbox_id: str, mail_id: str, attachment_id: str
    ) -> Dict[str, Any]:
        """Fetch an attachment (metadata plus base64 data)."""
        return self._request(
            "GET",
            f"/v1/mailboxes/{mailbox_id}/mails/{mail_id}/attachments/{attachment_id}",
        )

    def delete_attachment(
        self, mailbox_id: str, mail_id: str, attachment_id: str
    ) -> None:
        """Delete a single attachment."""
        self._request(
            "DELETE",
            f"/v1/mailboxes/{mailbox_id}/mails/{mail_id}/attachments/{attachment_id}",
            ok_status=(204,),
        )

    def delete_attachments(
        self, mailbox_id: str, mail_id: str, ids: List[str]
    ) -> None:
        """Delete multiple attachments from a mail in a single request.
        
        Args:
            mailbox_id: Mailbox identifier.
            mail_id: Mail identifier.
            ids: Array of attachment identifiers to delete.
            
        Note:
            Attachment summaries are automatically refreshed after deletion.
            Silently skips non-existent attachment IDs.
        """
        if not ids:
            raise MinuteMailError("ids cannot be empty")
        payload = {"ids": ids}
        self._request(
            "DELETE",
            f"/v1/mailboxes/{mailbox_id}/mails/{mail_id}/attachments",
            json=payload,
            ok_status=(204,),
        )

    def create_attachment(
        self,
        mailbox_id: str,
        mail_id: str,
        *,
        filename: str,
        data: Any,
        content_type: Optional[str] = None,
        expires_in: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Upload an attachment to a mail.

        Args:
            mailbox_id: Mailbox identifier.
            mail_id: Mail identifier.
            filename: Name for the attachment.
            data: Attachment content (bytes, str, or file-like).
            content_type: Optional MIME type.
            expires_in: Optional lifetime in minutes.
        """
        encoded, size_bytes = self._encode_attachment_data(data)
        payload: Dict[str, Any] = {
            "filename": filename,
            "data": encoded,
            "sizeBytes": size_bytes,
        }
        if content_type is not None:
            payload["contentType"] = content_type
        if expires_in is not None:
            payload["expiresIn"] = expires_in
        return self._request(
            "POST",
            f"/v1/mailboxes/{mailbox_id}/mails/{mail_id}/attachments",
            json=payload,
            ok_status=(201,),
        )

    # --- Domains ---

    def list_domains(self) -> Dict[str, Any]:
        """Return `{"domains":[...]}` of all custom domains."""
        return self._request("GET", "/v1/domains")

    def create_domain(self, name: str) -> Dict[str, Any]:
        """Add a custom domain for the tenant.

        Args:
            name: Domain name (e.g., 'example.com').
        """
        payload = {"name": name}
        return self._request("POST", "/v1/domains", json=payload, ok_status=(201,))

    def verify_domain(self, domain_id: str) -> Dict[str, Any]:
        """Trigger TXT + MX DNS verification for a domain.

        Returns:
            Dict with txt_verified, mx_verified booleans and optional error messages.
        """
        return self._request("POST", f"/v1/domains/{domain_id}/verify")

    def delete_domain(self, domain_id: str) -> Dict[str, Any]:
        """Delete a custom domain.

        Returns:
            {"status": "deleted", "id": "..."} (HTTP 202 Accepted).
        """
        return self._request("DELETE", f"/v1/domains/{domain_id}", ok_status=(202,))

    # --- Team Members ---

    def list_members(self) -> Dict[str, Any]:
        """Return `{"members":[...]}` of all team members."""
        return self._request("GET", "/v1/members")

    def create_member(
        self,
        *,
        user_id: str,
        username: str,
        email: str,
        status: str,
    ) -> Dict[str, Any]:
        """Add a team member directly.

        Args:
            user_id: Unique user identifier.
            username: Display name.
            email: Member email address.
            status: Member status (e.g., 'ACTIVE').
        """
        payload = {
            "user_id": user_id,
            "username": username,
            "email": email,
            "status": status,
        }
        return self._request("POST", "/v1/members", json=payload, ok_status=(201,))

    def get_member(self, member_id: str) -> Dict[str, Any]:
        """Fetch a team member by id."""
        return self._request("GET", f"/v1/members/{member_id}")

    def delete_member(self, member_id: str) -> Dict[str, Any]:
        """Remove a team member.

        Returns:
            {"status": "deleted", "id": "..."} (HTTP 202 Accepted).
        """
        return self._request("DELETE", f"/v1/members/{member_id}", ok_status=(202,))

    def delete_all_members(self) -> Dict[str, Any]:
        """Remove all team members.

        Returns:
            {"status": "deleted", "count": N, ...}
        """
        return self._request("DELETE", "/v1/members", ok_status=(200,))

    # --- Invitations ---

    def list_invitations(self) -> Dict[str, Any]:
        """Return `{"invitations":[...]}` of all pending invitations."""
        return self._request("GET", "/v1/invitations")

    def create_invitation(self, email: str) -> Dict[str, Any]:
        """Invite a user to the team by email.

        Args:
            email: Invitee email address.
        """
        payload = {"email": email}
        return self._request("POST", "/v1/invitations", json=payload, ok_status=(201,))

    def delete_invitation(self, invitation_id: str) -> Dict[str, Any]:
        """Cancel a pending invitation."""
        return self._request("DELETE", f"/v1/invitations/{invitation_id}")

    # --- Identities (OAuth Clients) ---

    def list_oauth_clients(self) -> Dict[str, Any]:
        """Return `{"clients":[...]}` of all OAuth clients."""
        return self._request("GET", "/v1/identities/clients")

    def create_oauth_client(
        self,
        *,
        name: str,
        redirect_uris: List[str],
        provider_type: str = "custom",
        provider_label: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create an OAuth client.

        Args:
            name: Client display name.
            redirect_uris: List of allowed redirect URIs.
            provider_type: One of 'google', 'github', 'apple', 'facebook', 'custom'.
            provider_label: Label for custom providers (required if provider_type='custom').
        """
        payload: Dict[str, Any] = {
            "name": name,
            "redirectUris": redirect_uris,
            "providerType": provider_type,
        }
        if provider_label is not None:
            payload["providerLabel"] = provider_label
        return self._request(
            "POST", "/v1/identities/clients", json=payload, ok_status=(201,)
        )

    def get_oauth_client(self, client_id: str) -> Dict[str, Any]:
        """Fetch an OAuth client by ID."""
        return self._request("GET", f"/v1/identities/clients/{client_id}")

    def delete_oauth_client(self, client_id: str) -> None:
        """Delete an OAuth client."""
        self._request(
            "DELETE", f"/v1/identities/clients/{client_id}", ok_status=(204,)
        )

    def rotate_oauth_client_secret(self, client_id: str) -> Dict[str, Any]:
        """Rotate the secret for an OAuth client.

        Returns:
            {"clientSecret": "new_secret"} — old secret is invalidated.
        """
        return self._request(
            "POST", f"/v1/identities/clients/{client_id}/rotate-secret"
        )

    # --- Identities ---

    def list_identities(
        self,
        *,
        client_id: Optional[str] = None,
        mailbox_address: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Return `{"identities":[...]}`, optionally filtered.

        Args:
            client_id: Filter by OAuth client ID.
            mailbox_address: Filter by mailbox address.
        """
        params = {}
        if client_id:
            params["clientId"] = client_id
        if mailbox_address:
            params["mailboxAddress"] = mailbox_address
        return self._request("GET", "/v1/identities", params=params or None)

    def create_identity(
        self,
        *,
        client_id: str,
        mailbox_address: str,
        username: Optional[str] = None,
        name: Optional[str] = None,
        avatar_url: Optional[str] = None,
        email_verified: Optional[bool] = None,
        claims: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Create a mock identity for OAuth testing.

        Args:
            client_id: OAuth client ID.
            mailbox_address: Mailbox address for the identity (must contain '@').
            username: Defaults to local part of mailbox_address if omitted.
            name: Defaults to username if omitted.
            avatar_url: Optional avatar URL.
            email_verified: Drives the `email_verified` claim issued for this
                identity. Defaults to True server-side.
            claims: Custom claims (e.g. ``{"role": "admin"}``) merged into
                issued ID tokens and userinfo. Only supported on **custom**
                provider clients — the API rejects claims for
                google/github/apple/facebook clients, matching real providers.
                Reserved claim names are rejected by the API.
        """
        payload: Dict[str, Any] = {
            "clientId": client_id,
            "mailboxAddress": mailbox_address,
        }
        if username is not None:
            payload["username"] = username
        if name is not None:
            payload["name"] = name
        if avatar_url is not None:
            payload["avatarUrl"] = avatar_url
        if email_verified is not None:
            payload["emailVerified"] = email_verified
        if claims is not None:
            payload["claims"] = claims
        return self._request("POST", "/v1/identities", json=payload, ok_status=(201,))

    def update_identity(
        self,
        identity_id: str,
        *,
        username: Optional[str] = None,
        name: Optional[str] = None,
        avatar_url: Optional[str] = None,
        is_active: Optional[bool] = None,
        email_verified: Optional[bool] = None,
        claims: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Partially update a mock identity.

        Only the provided fields are changed; `claims` replaces the existing
        claims wholesale when given.

        Args:
            identity_id: Identity ID.
            username: New username.
            name: New display name.
            avatar_url: New avatar URL.
            is_active: False deactivates the identity — it is then skipped by
                the consent screen until reactivated.
            email_verified: Sets the `email_verified` claim issued for this
                identity.
            claims: Custom claims merged into issued ID tokens and userinfo.
                Replaces existing claims wholesale when provided. Only
                supported on **custom** provider clients (the API rejects
                claims for google/github/apple/facebook clients, matching
                real providers). Reserved claim names (sub, email, ...) are
                rejected.

        Returns:
            The updated identity.
        """
        payload: Dict[str, Any] = {}
        if username is not None:
            payload["username"] = username
        if name is not None:
            payload["name"] = name
        if avatar_url is not None:
            payload["avatarUrl"] = avatar_url
        if is_active is not None:
            payload["isActive"] = is_active
        if email_verified is not None:
            payload["emailVerified"] = email_verified
        if claims is not None:
            payload["claims"] = claims
        if not payload:
            raise ValueError("update_identity requires at least one field to update")
        return self._request("PATCH", f"/v1/identities/{identity_id}", json=payload)

    def get_identity(self, identity_id: str) -> Dict[str, Any]:
        """Fetch an identity by ID."""
        return self._request("GET", f"/v1/identities/{identity_id}")

    def delete_identity(self, identity_id: str) -> None:
        """Delete an identity."""
        self._request("DELETE", f"/v1/identities/{identity_id}", ok_status=(204,))

    # --- API Keys ---

    def list_api_keys(self) -> Dict[str, Any]:
        """Return `{"api_keys":[...]}` of all API keys for the tenant."""
        return self._request("GET", "/v1/api-keys")

    def create_api_key(
        self,
        *,
        name: str,
        scopes: Optional[List[str]] = None,
        domains: Optional[List[str]] = None,
        expires_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a new API key.

        Args:
            name: Human-readable key name.
            scopes: List of scope strings (empty/None = full access).
            domains: List of domains the key is restricted to.
            expires_at: RFC 3339 expiry timestamp.

        Returns:
            API key dict including the plaintext `api_key` field (shown once).
        """
        payload: Dict[str, Any] = {"name": name}
        if scopes is not None:
            payload["scopes"] = scopes
        if domains is not None:
            payload["domains"] = domains
        if expires_at is not None:
            payload["expires_at"] = expires_at
        return self._request("POST", "/v1/api-keys", json=payload, ok_status=(201,))

    def delete_api_key(self, key_id: str) -> Dict[str, Any]:
        """Revoke a single API key.

        Returns:
            {"status": "deleted", "id": "..."}
        """
        return self._request("DELETE", f"/v1/api-keys/{key_id}", ok_status=(200,))

    def delete_api_keys(self, owner: str) -> Dict[str, Any]:
        """Revoke all API keys belonging to an owner.

        Args:
            owner: User ID whose keys should be revoked.

        Returns:
            {"status": "deleted", "deleted": N}
        """
        payload = {"owner": owner}
        return self._request("DELETE", "/v1/api-keys", json=payload, ok_status=(200,))

    def update_api_key_scopes(self, key_id: str, scopes: List[str]) -> Dict[str, Any]:
        """Update the scopes on an existing API key.

        Args:
            key_id: API key identifier.
            scopes: New list of scope strings.

        Returns:
            {"status": "updated", "id": "...", "scopes": [...]}
        """
        payload = {"scopes": scopes}
        return self._request(
            "PUT", f"/v1/api-keys/{key_id}/scopes", json=payload, ok_status=(200,)
        )

    # --- Health ---

    def health(self) -> Dict[str, Any]:
        """Liveness probe."""
        return self._request("GET", "/health", auth_required=False)

    def ready(self) -> Dict[str, Any]:
        """Readiness probe."""
        return self._request("GET", "/ready", auth_required=False)

    # --- Internals ---

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        data: Any = None,
        files: Any = None,
        headers: Optional[Dict[str, str]] = None,
        ok_status: Sequence[int] = (200,),
        auth_required: bool = True,
    ) -> Any:
        url = f"{self.base_url}{path}"
        request_headers = {"Accept": "application/json"}
        if headers:
            request_headers.update(headers)
        if auth_required and "Authorization" not in request_headers:
            request_headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            response = self.session.request(
                method,
                url,
                params=params,
                json=json,
                data=data,
                files=files,
                headers=request_headers,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise TransportError(str(exc)) from exc

        if response.status_code not in ok_status:
            error_body = None
            error_code = None
            message = None
            try:
                error_body = response.json()
                if isinstance(error_body, dict):
                    error_code = error_body.get("error")
                    message = error_body.get("message")
            except ValueError:
                error_body = response.text
            raise APIError(
                response.status_code,
                error=error_code,
                message=message,
                response_text=response.text,
            )

        if response.status_code == 204:
            return None
        if not response.content:
            return None

        content_type = response.headers.get("Content-Type", "")
        if "application/json" in content_type:
            try:
                return response.json()
            except ValueError:
                return response.text
        try:
            return response.json()
        except ValueError:
            return response.text

    @staticmethod
    def _encode_attachment_data(data: Any) -> Tuple[str, Optional[int]]:
        """
        Base64-encode attachment data and return (encoded, computed_size_bytes).
        Strings are UTF-8 encoded prior to base64.
        """
        raw = MinuteMailClient._coerce_attachment_bytes(data)[0]
        encoded = base64.b64encode(raw).decode("ascii")
        return encoded, len(raw)

    @staticmethod
    def _coerce_attachment_bytes(data: Any) -> Tuple[bytes, int]:
        """
        Convert supported attachment data into bytes and return (bytes, size_bytes).
        """
        if isinstance(data, str):
            raw = data.encode("utf-8")
        elif isinstance(data, (bytes, bytearray, memoryview)):
            raw = bytes(data)
        else:
            raise MinuteMailError(
                "data must be bytes, bytearray, memoryview, or str"
            )
        return raw, len(raw)
