import { createHash, randomBytes } from "node:crypto";
import { initializeApp } from "firebase-admin/app";
import { getAuth } from "firebase-admin/auth";
import { FieldValue, getFirestore, Timestamp } from "firebase-admin/firestore";
import { HttpsError, onCall } from "firebase-functions/v2/https";
import { defineString } from "firebase-functions/params";

initializeApp();

const db = getFirestore();
const ownerEmail = defineString("JOKO_OWNER_EMAIL");
const inviteBaseUrl = defineString("JOKO_INVITE_BASE_URL");

function requireAuth(request: { auth?: { uid: string; token: Record<string, unknown> } | null }) {
  if (!request.auth) throw new HttpsError("unauthenticated", "Sign in with Google first.");
  return request.auth;
}

function requireOwner(auth: { uid: string; token: Record<string, unknown> }) {
  if (auth.token.role !== "owner" || auth.token.status !== "active") {
    throw new HttpsError("permission-denied", "Owner access required.");
  }
}


async function requireActiveDevice(uid: string, deviceId: unknown) {
  if (typeof deviceId !== "string" || !/^[A-Za-z0-9_-]{12,80}$/.test(deviceId)) {
    throw new HttpsError("invalid-argument", "A valid registered device ID is required.");
  }
  const ref = db.doc(`users/${uid}/devices/${deviceId}`);
  const snap = await ref.get();
  if (!snap.exists || snap.get("status") !== "active") {
    throw new HttpsError("permission-denied", "This device is not registered or has been revoked.");
  }
  await ref.update({ lastSeenAt: FieldValue.serverTimestamp() });
}

function sha256(value: string): string {
  return createHash("sha256").update(value, "utf8").digest("hex");
}

/**
 * One-time bootstrap. Deploy with JOKO_OWNER_EMAIL set to the exact verified
 * Google account intended to own this installation. Never accept an email
 * supplied by the client as the owner identity.
 */
export const bootstrapOwner = onCall(async (request) => {
  const auth = requireAuth(request);
  const email = typeof auth.token.email === "string" ? auth.token.email.toLowerCase() : "";
  const verified = auth.token.email_verified === true;
  const configuredOwner = ownerEmail.value().trim().toLowerCase();

  if (!verified || !email || email !== configuredOwner) {
    throw new HttpsError("permission-denied", "This verified Google account is not configured as the Owner.");
  }

  const userRef = db.doc(`users/${auth.uid}`);
  const lockRef = db.doc("system/owner");
  await db.runTransaction(async (tx) => {
    const lock = await tx.get(lockRef);
    const user = await tx.get(userRef);
    if (lock.exists && lock.get("uid") !== auth.uid) {
      throw new HttpsError("already-exists", "An Owner has already been initialized.");
    }
    if (user.exists && user.get("role") !== "owner") {
      throw new HttpsError("failed-precondition", "This account already has a non-owner record.");
    }
    tx.set(lockRef, { uid: auth.uid, email, createdAt: FieldValue.serverTimestamp() });
    tx.set(userRef, { uid: auth.uid, email, role: "owner", status: "active", updatedAt: FieldValue.serverTimestamp() }, { merge: true });
  });

  await getAuth().setCustomUserClaims(auth.uid, { role: "owner", status: "active" });
  return { ok: true };
});

/** Creates a single-use invitation for a Shared User. */
export const createSharedUserInvite = onCall(async (request) => {
  const auth = requireAuth(request);
  requireOwner(auth);
  await requireActiveDevice(auth.uid, request.data?.deviceId);

  const email = typeof request.data?.email === "string" ? request.data.email.trim().toLowerCase() : "";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    throw new HttpsError("invalid-argument", "A valid invitee Gmail address is required.");
  }

  const rawToken = randomBytes(32).toString("base64url");
  const inviteId = randomBytes(16).toString("hex");
  const expiresAt = Timestamp.fromMillis(Date.now() + 24 * 60 * 60 * 1000);
  await db.doc(`invitations/${inviteId}`).create({
    email,
    tokenHash: sha256(rawToken),
    status: "pending",
    createdBy: auth.uid,
    createdAt: FieldValue.serverTimestamp(),
    expiresAt,
  });

  const base = inviteBaseUrl.value().replace(/\/$/, "");
  return { inviteId, inviteUrl: `${base}/accept-invite?inviteId=${inviteId}&token=${rawToken}`, expiresAt: expiresAt.toDate().toISOString() };
});

/** Accepts only a matching, verified Google identity and a live one-time token. */
export const acceptSharedUserInvite = onCall(async (request) => {
  const auth = requireAuth(request);
  const email = typeof auth.token.email === "string" ? auth.token.email.toLowerCase() : "";
  if (auth.token.email_verified !== true || !email) {
    throw new HttpsError("permission-denied", "A verified Google email is required.");
  }

  const inviteId = typeof request.data?.inviteId === "string" ? request.data.inviteId : "";
  const token = typeof request.data?.token === "string" ? request.data.token : "";
  if (!/^[a-f0-9]{32}$/.test(inviteId) || token.length < 32 || token.length > 128) {
    throw new HttpsError("invalid-argument", "Invalid invitation.");
  }

  const inviteRef = db.doc(`invitations/${inviteId}`);
  await db.runTransaction(async (tx) => {
    const invite = await tx.get(inviteRef);
    if (!invite.exists) throw new HttpsError("not-found", "Invitation not found.");
    const data = invite.data()!;
    if (data.status !== "pending" || data.email !== email || data.expiresAt.toMillis() <= Date.now() || data.tokenHash !== sha256(token)) {
      throw new HttpsError("permission-denied", "Invitation is invalid, expired, or belongs to another Google account.");
    }
    const userRef = db.doc(`users/${auth.uid}`);
    const existingUser = await tx.get(userRef);
    if (existingUser.exists) {
      throw new HttpsError("already-exists", "This Google account already has an access record. Ask the Owner to manage its existing access.");
    }
    tx.create(userRef, { uid: auth.uid, email, role: "shared_user", status: "active", createdAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp() });
    tx.update(inviteRef, { status: "accepted", acceptedBy: auth.uid, acceptedAt: FieldValue.serverTimestamp(), tokenHash: FieldValue.delete() });
  });

  await getAuth().setCustomUserClaims(auth.uid, { role: "shared_user", status: "active" });
  return { ok: true };
});

/** Registers one app installation; each device gets an independent record. */
export const registerDevice = onCall(async (request) => {
  const auth = requireAuth(request);
  if (auth.token.status !== "active") throw new HttpsError("permission-denied", "Active account required.");
  const deviceId = typeof request.data?.deviceId === "string" ? request.data.deviceId : "";
  const label = typeof request.data?.label === "string" ? request.data.label.slice(0, 80) : "Android device";
  if (!/^[A-Za-z0-9_-]{12,80}$/.test(deviceId)) throw new HttpsError("invalid-argument", "Invalid device identifier.");

  const deviceRef = db.doc(`users/${auth.uid}/devices/${deviceId}`);
  await db.runTransaction(async (tx) => {
    const existing = await tx.get(deviceRef);
    if (existing.exists && existing.get("status") === "revoked") {
      throw new HttpsError("permission-denied", "A revoked device ID cannot be reactivated. Reinstall or clear app data to create a new device identity.");
    }
    tx.set(deviceRef, {
      label, status: "active",
      registeredAt: existing.exists ? existing.get("registeredAt") : FieldValue.serverTimestamp(),
      lastSeenAt: FieldValue.serverTimestamp(),
    }, { merge: true });
  });
  return { ok: true };
});

/** Owner can revoke one device without affecting other registered devices. */
export const revokeDevice = onCall(async (request) => {
  const auth = requireAuth(request);
  requireOwner(auth);
  await requireActiveDevice(auth.uid, request.data?.requestingDeviceId);
  const uid = typeof request.data?.uid === "string" ? request.data.uid : "";
  const deviceId = typeof request.data?.deviceId === "string" ? request.data.deviceId : "";
  if (!uid || !/^[A-Za-z0-9_-]{12,80}$/.test(deviceId)) throw new HttpsError("invalid-argument", "Invalid user or device.");
  if (uid === auth.uid && deviceId === request.data?.requestingDeviceId) {
    throw new HttpsError("failed-precondition", "Owner cannot revoke the device currently used for this action.");
  }

  const deviceRef = db.doc(`users/${uid}/devices/${deviceId}`);
  await db.runTransaction(async (tx) => {
    const device = await tx.get(deviceRef);
    if (!device.exists) throw new HttpsError("not-found", "Device not found.");
    tx.update(deviceRef, { status: "revoked", revokedAt: FieldValue.serverTimestamp(), revokedBy: auth.uid });
  });
  return { ok: true };
});

/** Lists devices belonging to the caller, or all accounts' devices for Owner. */
export const listManagedDevices = onCall(async (request) => {
  const auth = requireAuth(request);
  if (auth.token.status !== "active") throw new HttpsError("permission-denied", "Active account required.");
  await requireActiveDevice(auth.uid, request.data?.deviceId);

  const requestedUid = typeof request.data?.uid === "string" ? request.data.uid : "";
  const targetUid = requestedUid || auth.uid;
  if (targetUid !== auth.uid) requireOwner(auth);

  const userSnap = await db.doc(`users/${targetUid}`).get();
  if (!userSnap.exists) throw new HttpsError("not-found", "Account not found.");
  const devicesSnap = await db.collection(`users/${targetUid}/devices`).get();
  return {
    uid: targetUid,
    email: userSnap.get("email") ?? "",
    role: userSnap.get("role") ?? "unknown",
    status: userSnap.get("status") ?? "unknown",
    devices: devicesSnap.docs.map((doc) => {
      const data = doc.data();
      return {
        deviceId: doc.id,
        label: data.label ?? "Android device",
        status: data.status ?? "unknown",
        registeredAt: data.registeredAt?.toDate?.().toISOString?.() ?? null,
        lastSeenAt: data.lastSeenAt?.toDate?.().toISOString?.() ?? null,
      };
    }),
  };
});

/** Updates the current device's last-seen timestamp and rejects revoked devices. */
export const verifyCurrentDevice = onCall(async (request) => {
  const auth = requireAuth(request);
  if (auth.token.status !== "active") throw new HttpsError("permission-denied", "Account is not active.");
  const deviceId = typeof request.data?.deviceId === "string" ? request.data.deviceId : "";
  if (!/^[A-Za-z0-9_-]{12,80}$/.test(deviceId)) throw new HttpsError("invalid-argument", "Invalid device identifier.");

  const deviceRef = db.doc(`users/${auth.uid}/devices/${deviceId}`);
  const snap = await deviceRef.get();
  if (!snap.exists || snap.get("status") !== "active") {
    throw new HttpsError("permission-denied", "This device is not registered or has been revoked.");
  }
  await deviceRef.update({ lastSeenAt: FieldValue.serverTimestamp() });
  return { ok: true };
});

/** Owner-only account directory for selecting a Shared User's device list. */
export const listManagedAccounts = onCall(async (request) => {
  const auth = requireAuth(request);
  requireOwner(auth);
  await requireActiveDevice(auth.uid, request.data?.deviceId);
  const users = await db.collection("users").limit(100).get();
  return {
    accounts: users.docs.map((doc) => ({
      uid: doc.id,
      email: doc.get("email") ?? "",
      role: doc.get("role") ?? "unknown",
      status: doc.get("status") ?? "unknown",
    })),
  };
});
