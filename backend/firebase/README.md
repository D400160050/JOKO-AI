# JOKO AI Firebase backend foundation

This directory contains the initial Firebase security configuration for the Owner / Shared User account design.

## Included
- `firestore.rules`: clients cannot create accounts, promote themselves, edit roles, create invitations, or revoke devices directly.
- `firebase.json`: points Firebase CLI to the Firestore rules file.

## Not yet configured or deployed
- No Firebase project ID is selected.
- Google Authentication provider is not enabled.
- No Cloud Functions are deployed.
- No email delivery provider or sender domain is configured.
- No Owner UID / allowlist is configured.
- These rules are not active until deployed to the intended Firebase project.

## Required next implementation
1. Create/select a Firebase project owned by the project owner.
2. Enable Google as an Authentication provider.
3. Implement callable/HTTPS Cloud Functions using the Admin SDK for first-owner bootstrap, invite creation, invite acceptance, device registration, and revocation.
4. Set custom claims only from trusted backend code: `role` and `status`.
5. Configure an email provider and verified sender domain; never put provider secrets in the Android app or repository.
6. Deploy rules and functions, then test with Firebase Emulator Suite before production.
7. Add the Firebase Android SDK and Google sign-in flow to the Android app only after the backend contract is ready.

## Security model
Firestore client writes are denied for all account, invitation, and device records. Trusted Cloud Functions using the Admin SDK perform mutations after verifying the caller's Firebase Auth identity, custom claims, invite token hash, invited email, expiry, and device ownership. Shared Users may have multiple device records; revoking one device must not revoke the user's other devices. Revoking a user must invalidate all their sessions and backend access.

The local six-digit app PIN is a per-device convenience lock, not the Owner credential. It must never be used as proof of Owner status.
