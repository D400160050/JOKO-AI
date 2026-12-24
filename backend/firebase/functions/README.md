# JOKO AI Cloud Functions scaffold

Node.js 20 + TypeScript Firebase Functions using the Admin SDK.

## Functions
- `bootstrapOwner`: one-time owner bootstrap; requires verified Google email matching server parameter `JOKO_OWNER_EMAIL` and a global owner lock.
- `createSharedUserInvite`: Owner-only, single-use invitation with a 24-hour expiry; only the token hash is stored.
- `acceptSharedUserInvite`: checks verified Google email, token hash, status, and expiry before assigning Shared User.
- `registerDevice`: records an independent device under the authenticated user.
- `revokeDevice`: Owner-only revocation of one device.
- `listManagedDevices` / `listManagedAccounts`: retrieve the caller's devices and the Owner's account/device directory.
- `verifyCurrentDevice`: verifies the current installation remains registered and active.

## Setup (not yet performed)
1. Set `JOKO_OWNER_EMAIL` to the exact verified Google account chosen through the app's Google sign-in flow.
2. Set `JOKO_INVITE_BASE_URL` to the HTTPS URL of the invitation-acceptance web page.
3. Configure Firebase project and deploy only after emulator tests and a security review.
4. Connect a transactional email provider before production. The current callable returns an invitation URL to the Owner UI; it does not send email yet.
5. Install dependencies and run `npm run build` from this directory.

No credentials, project IDs, email addresses, or private keys belong in this repository. This is an implementation scaffold, not a deployed service. Recheck Firebase Functions/Firestore security rules and add account suspension, full-user revocation, App Check, rate limits, audit logging, and automated tests before production. Device revocation is enforced only on backend operations that call `verifyCurrentDevice` (or equivalent server-side device validation); it does not remotely uninstall the app or automatically terminate every Firebase session. Wire device verification into every protected backend operation before production.

The invitation URL contains a single-use bearer token. The app must display/share it only to the Owner and the email delivery layer must send it only to the invited address. Never log the raw token.
