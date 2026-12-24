# JOKO AI Account, Invitations, and Device Access

## Status
Design specification only. No Firebase project, authentication provider, email delivery service, or backend has been configured yet.

## Roles
- Exactly one primary Owner account for the JOKO AI installation.
- Shared Users are invited by the Owner through an email address.
- The first person to install the APK or sign in must never automatically become Owner.
- Role assignment and authorization are enforced by the backend, not trusted from Android client state.

## Google sign-in and invitation flow
1. Owner signs in with Google.
2. Backend verifies the Google identity token and checks the Owner identity against a server-controlled owner allowlist/initialization procedure.
3. Owner opens Settings > Shared Users > Invite by Gmail and enters the invitee's email.
4. Backend creates a cryptographically random, single-use invitation token, stores only its hash, and sets an expiry (default 24 hours).
5. Email contains a one-time HTTPS acceptance link.
6. Invitee signs in with Google. Backend verifies that the authenticated email matches the invited address and that the invitation is valid and unused.
7. Backend consumes the invitation and assigns the Shared User role.
8. Re-sending an invite invalidates the previous pending token.

## Multi-device policy
- One Shared User Google account may sign in on multiple phones.
- Every successful app installation/session is registered as a distinct device record.
- Owner can view each registered device (user label, device nickname, app version, last active time, and session status).
- Owner can revoke an individual device session without removing the Shared User account from other devices.
- Owner can revoke the Shared User entirely, which invalidates all of that user's sessions.
- Device labels are user-editable; do not rely on hardware identifiers or collect unnecessary device fingerprints.
- Each phone has its own local app-unlock PIN. Changing a PIN on one phone does not change PINs on other phones.

## Suggested backend data model
- users/{uid}: normalizedEmail, role, status, createdAt
- invitations/{inviteId}: email, role, tokenHash, status, expiresAt, createdBy, createdAt
- users/{uid}/devices/{deviceId}: nickname, appVersion, createdAt, lastSeenAt, revokedAt, sessionStatus

Do not store raw invitation tokens, passwords, or local PINs in Firestore. Use server timestamps and backend validation.

## Authorization requirements
- Firestore Security Rules deny client-side role escalation and direct writes to privileged fields.
- Privileged actions (invite, accept, revoke device, revoke user, owner changes) go through authenticated backend functions.
- Backend verifies caller UID, role, invitation state, email match, expiry, and device ownership on every action.
- Owner identity changes require a separate recovery/ownership-transfer procedure; Shared Users cannot initiate them.
- Use Firebase Authentication with Google provider, Cloud Functions, Firestore, and an email delivery provider, subject to configuration and deployment.

## Local PIN security
- PINs are device-local and are not sent to the invitation email or stored as plaintext in the backend.
- Use Android Keystore-backed protection for local verifier/key material where feasible, and rate-limit failed attempts.
- A local PIN gate is a convenience barrier, not a guarantee against a modified/reverse-engineered APK. Backend authorization remains the authority for account roles and shared resources.

## Acceptance tests
- Owner can invite a Gmail address and invitee can accept only while signed in to that same address.
- Expired, reused, revoked, or mismatched-email invitations are rejected.
- One Shared User can sign in on multiple phones and each appears as a separate device.
- Revoking one device ends access only on that device.
- Revoking the Shared User ends access on all devices.
- Shared User cannot invite users, assign Owner, change roles, or revoke the Owner.
- Local PIN changes on one phone do not affect any other phone.
