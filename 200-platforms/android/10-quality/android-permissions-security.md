---
title: "Android permissions and data security: access, storage, and trust boundaries"
created: 2025-12-17
modified: 2026-11-06
type: deep-dive
status: published
area: android
confidence: high
cs-foundations: [access-control, sandboxing, process-isolation, encryption, threat-modeling]
tags:
  - topic/android
  - topic/security
  - type/deep-dive
  - level/intermediate
related:
  - "[[android-app-components]]"
  - "[[android-data-persistence]]"
  - "[[android-networking]]"
  - "[[android-process-memory]]"
  - "[[android-kernel-extensions]]"
prerequisites:
  - "[[android-overview]]"
  - "[[android-app-components]]"
reading_time: 22
difficulty: 6
---

# Android permissions and data security: access, storage, and trust boundaries

An Android app's security is not one permission dialog or one encryption library. A user may grant access to one capability, an app can still expose an exported component that trusts untrusted input, and an encrypted key can still be misused by compromised code that is allowed to call it. To reason about a feature, follow the data and authority across boundaries: **who is asking, which operation is needed, what is exposed, how long access lasts, and what remains protected if one layer fails?**

This chapter builds that model around four practical questions:

1. Does the feature need a permission at all, or can a system picker provide a narrower grant?
2. How should the app request, recheck, and gracefully handle the user's choice?
3. Which data needs protection at rest, and what does Android Keystore actually protect?
4. Which components, intents, providers, network endpoints, and credentials cross a trust boundary?

It replaces old fixed permission-group assumptions and the deprecated AndroidX Security Crypto recipes with current platform guidance. The examples show the security boundary each API provides—and the parts your app must still enforce.

## The model: several independent boundaries

Android combines OS process isolation, Linux user/group ownership, SELinux policy, framework permissions, component export rules, URI grants, and app-level validation. These mechanisms overlap, but they do not mean the same thing.

| Mechanism | What it controls | What it does not establish by itself |
|---|---|---|
| **App sandbox and UID** | Separates each app's private files and process access under the kernel's user/group model | Safety from malicious code running as the same app UID, an unlocked compromised process, or a privileged/root compromise |
| **SELinux (MAC)** | Adds system-enforced policy over processes and resources, including confinement beyond ordinary UID ownership | A replacement for app authorization or input validation |
| **Manifest/runtime permission** | Gates access to platform-protected data or operations according to permission protection level and current user/system state | That the app uses the granted data appropriately or has permission forever |
| **Component export and component permission** | Defines whether another app may address an Activity, Service, receiver, or provider and what permission gates it | That an external intent, URI, or extra is trustworthy |
| **URI grant or `PendingIntent`** | Delegates bounded access or a pre-authorized operation across an app boundary | That every delegated operation is safe, correctly scoped, or immutable unless configured that way |
| **App-level validation and server authorization** | Checks whether a requested action is valid for this account, resource, and state | That a client-supplied claim is authentic merely because it came from the app UI |

Android assigns apps sandbox identities and applies kernel policy; SELinux adds mandatory access control (MAC). App permissions are another policy layer. A `PendingIntent` or temporary content URI grant is closer to a capability: the holder receives a specific authority that the creator delegated. But a `CAMERA` permission is not itself proof that every API request is safe, and a permission prompt is not a server-side authorization check. For the component, process, and URI boundaries behind this model, continue to [[android-app-components]], [[android-kernel-extensions]], and [[android-data-persistence]].

The design goal is **least privilege**: request or delegate only the authority the user action needs, for no longer than needed, and validate the operation at the boundary where it is used. This is a design principle, not “ask at runtime and security is solved.”

```mermaid
flowchart LR
    U[User chooses a feature] --> N{Can a system picker do it?}
    N -->|yes| G[Use narrow URI grant]
    N -->|no| P[Declare and request minimum permission]
    G --> V[Validate input and operation]
    P --> V
    V --> A[Authorize locally or on the server]
    A --> L[Use data; release access and references when done]
```

## Permission types and current user state

The word “permission” covers multiple platform mechanisms. For app manifest permissions, the `protectionLevel` determines how the system grants authority. Common cases include:

| Kind | Typical grant path | Example/use |
|---|---|---|
| **Normal** | Granted at install/update when declared; intended for low-risk capabilities | `INTERNET`, `VIBRATE` |
| **Dangerous/runtime** | Declared, then requested while the app runs when a user-facing feature needs it | `CAMERA`, `RECORD_AUDIO`, foreground location |
| **Signature** | Granted to apps signed with the same certificate as the permission owner, subject to the permission definition | A custom permission between apps you publish under one signing identity |
| **Privileged / role / special access** | Available only under additional platform, installer, role, or Settings policy | All-files access, overlay access, selected special operations |

The platform reference defines more protection-level flags and combinations; do not infer grant behavior from a permission's name. In particular, “dangerous” is a platform protection category, not a statement that every legitimate use is unsafe. Normal is also not a guarantee that the operation is harmless in every product context.

Permission groups are not an app contract. Android may use groups to reduce repeated system dialogs, but its request guidance says apps must not assume a stable group or infer a second permission's grant from the first. Check each permission your feature needs. Special app access is different again: some powerful capabilities are granted through a Settings flow rather than an ordinary runtime prompt.

Permission status is time-dependent. A user can deny, grant approximate rather than precise location, select only some media, choose one-time access where offered, change access in Settings, or have an unused permission reset by the platform. OS version, target SDK, device policy, app operation, and the user's previous choice all affect the flow. **Recheck immediately before using protected data or starting the protected operation.** A cached Boolean from app startup is not a durable authorization token.

## Ask when the feature needs it—and accept “no”

A robust request sequence starts from an action the user initiated, not from a splash screen asking for a list of unrelated privileges:

1. **Look for a narrower API.** A photo or document picker can return a URI for selected content; a chooser can let the user share a file without broad library access.
2. **Explain the capability in product language.** Before triggering a system prompt, show a short rationale only when it helps the user understand a denied permission. Do not create a blocking explanation loop.
3. **Request the specific permission.** With AndroidX, Activity Result contracts keep registration and result handling tied to the Activity/Fragment lifecycle.
4. **Branch on the result and inspect the actual access level.** A grant may still be approximate, one-time, partial, or limited to a narrower scope than the feature can optionally use.
5. **Degrade gracefully.** If access is denied, preserve the rest of the app and offer a safe alternative, retry, or a user-initiated Settings route where appropriate.
6. **Recheck at use time.** Permissions may be revoked while the process is alive or reset while the app is unused.

```kotlin
private val requestCamera = registerForActivityResult(
    ActivityResultContracts.RequestPermission()
) { granted ->
    if (granted) {
        openScanner()
    } else {
        showScannerWithoutCameraFallback()
    }
}

fun onScanButtonPressed() {
    when {
        ContextCompat.checkSelfPermission(
            requireContext(), Manifest.permission.CAMERA
        ) == PackageManager.PERMISSION_GRANTED -> openScanner()

        shouldShowRequestPermissionRationale(Manifest.permission.CAMERA) ->
            showCameraExplanation(
                onContinue = { requestCamera.launch(Manifest.permission.CAMERA) },
                onCancel = { showManualCodeEntry() }
            )

        else -> requestCamera.launch(Manifest.permission.CAMERA)
    }
}
```

The last branch does **not** mean “this is definitely the first request.” A false rationale result can mean the system is not recommending another explanation, that this is the first request, or that access is unavailable for another reason. Avoid app state machines built around an assumed number of denials. If another request is no longer useful, keep the feature optional and show an explicit, user-controlled Settings action rather than repeatedly prompting.

For a feature that genuinely requires multiple permissions at once, request only that set and handle every result independently. For example, an AR screen might still offer a camera-only mode if precise location is refused. Do not ask for calendar, microphone, and location together “just in case.”

The request is a small state machine whose outcome is a capability check, not a permanent fact stored at launch:

```mermaid
flowchart TD
    Start((Start)) --> Invoke
    Invoke["User invokes feature"] --> Picker{"Can a picker satisfy it?"}
    Picker -->|yes| Narrow["Use narrower picker"]
    Picker -->|no| Check["Check permission"]
    Check -->|granted| Use["Use granted scope"]
    Check -->|not granted| Explain["Explain if useful"]
    Explain --> Request["Request permission"]
    Request -->|granted or limited| Use
    Request -->|denied| Fallback["Graceful fallback"]
    Use --> Recheck["Recheck before operation"]
    Recheck -->|still valid| Use
    Recheck -->|revoked or narrower| Fallback
    Narrow -->|URI grant returned| Use
    Narrow -->|cancelled| Fallback
```

The “limited” path matters: a user may choose approximate location or selected media. Treat that as a valid but narrower result and keep the feature within the authority actually granted.

## The permission changes that shape common features

Rather than memorizing a chronological list of every Android release, identify the current scope the app needs. The version history explains why old advice may fail:

| Platform change | Practical consequence |
|---|---|
| **Android 6.0 / API 23** | Dangerous permissions became runtime decisions for apps using the runtime model; checking and graceful denial became part of normal feature design. |
| **Android 10 / API 29** | Background location became a separate access case. Scoped storage changed how apps access shared external files and media. |
| **Android 11 / API 30** | One-time camera, microphone, and location options arrived; unused-app permission reset was introduced. Background location approval moved to a Settings flow on Android 11+ rather than appearing as “Allow all the time” in the ordinary runtime dialog. |
| **Android 12 / API 31** | Users can grant approximate location even when an app declares and requests precise location. Bluetooth scan/connect/advertise permissions replaced some older permission assumptions for newer targets. |
| **Android 13 / API 33** | `POST_NOTIFICATIONS` became a runtime permission for non-exempt notifications; shared-media permissions became more granular. |
| **Android 14 / API 34** | Selected Photos Access lets users grant access to selected images/videos. `READ_MEDIA_VISUAL_USER_SELECTED` matters when an app maintains its own gallery picker; the compatibility behavior and UX vary with target SDK and declaration. |

The table is a guide to migration pressure, not an exhaustive API matrix. Check the current platform guide for target-SDK-specific behavior and the exact permission you declare.

### Location: foreground, background, precise, approximate

Location has two independent dimensions: **when** the app may access it (foreground or background) and **how precise** the user allows it to be. Ask for `ACCESS_COARSE_LOCATION` when approximate location supports the feature; include `ACCESS_FINE_LOCATION` only when precise location is necessary. On Android 12 and later, a user may choose approximate access even when the app requests both. The app must remain correct at the granted precision.

Background access is a separate, more consequential use case. Request it only when a core feature needs updates while the user is not using the app, explain that behavior, and follow platform and distribution policy. On Android 11 and later, the user grants “Allow all the time” from a Settings screen. Do not launch that route at startup; guide the user from the feature that requires it. A foreground-location grant does not imply background access, and a location foreground service has its own declared type and lifecycle rules.

```xml
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
<!-- Add only if the feature loses essential behavior without precise location. -->
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<!-- Add only for a justified background-location feature and supported targets. -->
<uses-permission android:name="android.permission.ACCESS_BACKGROUND_LOCATION" />
```

If the feature is “show nearby places,” approximate location may be enough. If it is turn-by-turn navigation, the product can explain why precise location improves the route, while still handling approximate or denied access without crashing. See the official [location permissions](https://developer.android.com/develop/sensors-and-location/location/permissions) and [background-location](https://developer.android.com/develop/sensors-and-location/location/permissions/background) guidance for staged requests and target-version details.

### Photos, documents, media, and notifications

Use the **Photo Picker** when the user is selecting media for a specific action. It returns access to the chosen item without asking your app to browse the whole library. If you must build a gallery browser, use the media permissions that match the data and account for selected-only access on current Android versions. For documents and arbitrary files, the Storage Access Framework gives the user a document picker and a URI grant; do not request all-files access as a shortcut.

Android 13 introduced separate `READ_MEDIA_IMAGES`, `READ_MEDIA_VIDEO`, and `READ_MEDIA_AUDIO` runtime permissions for applicable shared-media use cases. Android 14 adds selected visual-media access and `READ_MEDIA_VISUAL_USER_SELECTED` for apps that maintain a custom picker. Compatibility mode and the list of visible items can vary with target SDK and declared permissions. A URI grant may be temporary; persist it only when the API and product need longer access, and release it when no longer needed.

For notifications, `POST_NOTIFICATIONS` is a runtime permission for non-exempt notifications on Android 13+. Ask when the user enables a feature that benefits from notifications, describe the value, and handle denial. Do not confuse notification permission with whether the app may start a foreground service; foreground-service execution and notification visibility have separate rules and exceptions.

For Bluetooth on Android 12+, declare only the `BLUETOOTH_SCAN`, `BLUETOOTH_CONNECT`, or `BLUETOOTH_ADVERTISE` operations the feature uses. `neverForLocation` on a scan declaration is appropriate only when scan results are never used to derive physical location; Android warns that some BLE beacons may then be filtered. A permission flag is a semantic claim about the app, not a general way to silence a prompt.

### Shared storage and all-files access

Scoped storage is about mediated access to shared external storage, not encryption. App-specific directories are accessible to the owning app without broad media permissions. MediaStore supports media workflows; the Photo Picker or Storage Access Framework provides narrower user-selected access. `MANAGE_EXTERNAL_STORAGE` is special all-files access with a Settings grant and distribution restrictions for core use cases such as file management. It is not an upgrade path for ordinary photo import or document attachment.

The behavior of legacy storage flags and read/write permissions depends on Android release and target SDK. Do not use the old table “Android 13 means these three permissions expose the entire gallery” as a universal rule; the user's selection and the app's declared permissions determine the access boundary. Test migration paths on the platform versions and target SDKs your app supports.

## Protect data at rest with an explicit key model

App-private storage is isolated from ordinary apps by the sandbox, but it is not automatically encrypted as an application-level data format. Decide what the data is, who could read it under your threat model, whether it must survive backup/restore, and whether the server can issue a revocable credential instead of the app storing a long-lived secret.

Android Keystore protects **key material**: keys generated or imported into the keystore can be non-exportable, and a device may bind them to secure hardware. Hardware backing is not guaranteed on every device or algorithm. A compromised app process may still ask the keystore to use a key that the app is authorized to use; Keystore makes extraction harder, not authorized in-process misuse impossible. Keys should encrypt data, not be treated as a place to store arbitrary passwords or API secrets.

The AndroidX Security Crypto library is no longer the default recommendation for new code: Android's cryptography guidance states that all APIs in `security-crypto` were deprecated in the stable 1.1.0 release and that no subsequent release is planned. Avoid adding a copied `EncryptedSharedPreferences` alpha dependency without a migration plan. Prefer platform cryptographic APIs and a maintained, reviewed data layer. DataStore is a persistence API, not an encryption scheme.

For a small encrypted value, a common platform design is AES/GCM with a random IV and a Keystore-managed key. Store the IV with the ciphertext and version the record format. Do not reuse an IV with the same GCM key. The following Java example illustrates one encryption/decryption round trip; production code must also define storage, backup/restore, migration, authentication requirements, and error handling.

```java
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

final class KeystoreGcmExample {
    private static final String ALIAS = "example-token-key-v1";
    private static final String ANDROID_KEY_STORE = "AndroidKeyStore";

    static SecretKey getOrCreateKey() throws Exception {
        KeyStore keyStore = KeyStore.getInstance(ANDROID_KEY_STORE);
        keyStore.load(null);
        if (keyStore.containsAlias(ALIAS)) {
            return ((KeyStore.SecretKeyEntry) keyStore.getEntry(ALIAS, null)).getSecretKey();
        }

        KeyGenerator generator = KeyGenerator.getInstance(
                KeyProperties.KEY_ALGORITHM_AES, ANDROID_KEY_STORE);
        generator.init(new KeyGenParameterSpec.Builder(
                ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build());
        return generator.generateKey();
    }

    static byte[][] encrypt(byte[] plaintext) throws Exception {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey());
        return new byte[][] { cipher.getIV(), cipher.doFinal(plaintext) };
    }

    static byte[] decrypt(byte[] iv, byte[] ciphertextAndTag) throws Exception {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, getOrCreateKey(), new GCMParameterSpec(128, iv));
        return cipher.doFinal(ciphertextAndTag);
    }
}
```

The GCM tag is included in the output of `doFinal`; decryption fails if the IV, ciphertext, tag, or key is wrong. Do not catch authentication failure and return plaintext or an empty credential. A production format should include an explicit version and unambiguous framing, delete or rotate stale aliases through a tested migration, and decide what to do when the keystore key is invalidated or unavailable. Keystore key availability and biometric/user-auth requirements are platform/version-specific; see the current platform and BiometricPrompt guidance before adding authentication-bound keys.

### Biometrics authenticate locally; cryptographic use needs a `CryptoObject`

`BiometricPrompt` presents a system-controlled authentication UI. A successful callback tells the app that the configured local authenticator accepted the user for that prompt. It does not send proof of the user's identity to your server, and it does not make a later database or network operation cryptographically dependent on that prompt.

When the requirement is “use this key only after a recent user authentication,” create a Keystore key with the appropriate authentication policy and pass a prepared `Cipher`, `Signature`, or other supported primitive through `BiometricPrompt.CryptoObject`. Perform the protected cryptographic operation only with the primitive returned by the successful authentication result. Handle cancellation, lockout, authenticator enrollment changes, device-credential fallback, and key invalidation. A biometric match used only to reveal a UI is a convenience gate; a CryptoObject/key policy can bind authentication to a cryptographic operation.

Do not store a fingerprint template in the app, treat a biometric callback as server login, or claim “hardware-backed” without checking the device and key properties. For server authentication use a protocol designed for server-verifiable credentials, such as Credential Manager/passkeys or a properly scoped session, and authorize each server action independently.

## Network trust: TLS first, pinning only with an operational plan

Use HTTPS with normal certificate-chain and hostname validation. Network Security Configuration lets an app declare cleartext and trust-anchor policy per domain. A simple production baseline can explicitly reject cleartext:

```xml
<!-- res/xml/network_security_config.xml -->
<network-security-config>
    <base-config cleartextTrafficPermitted="false" />
</network-security-config>
```

```xml
<!-- AndroidManifest.xml -->
<application
    android:networkSecurityConfig="@xml/network_security_config" />
```

Development endpoints should use a debug-specific configuration or a local test CA, not a broad HTTP exception shipped in the release build. A domain exception for cleartext weakens transport confidentiality and integrity for that domain; it does not become safe because the URL is called “localhost.”

Certificate pinning narrows the trust set beyond normal TLS validation, but creates an availability risk if certificates or keys rotate and the app cannot update. If you have a threat model that justifies pinning, plan backup pins, rotation, telemetry, an expiration/rollover strategy, and recovery before releasing. Android's Network Security Configuration documents that expired pins are no longer enforced, which is a trade-off rather than a free safety switch. Pinning is not a replacement for hostname validation, server authorization, or secure credential handling. For general HTTP/TLS behavior and client configuration, continue to [[android-networking]].

## External inputs and app components are hostile by default

An `Intent`, deep link, broadcast, content URI, notification action, or result from another app is input from outside the current trust boundary. Explicitly exported components can be legitimate entry points, but validate their data and enforce authorization before performing sensitive actions. Prefer a non-exported component for internal navigation; for cross-app access, expose the smallest surface and gate it with the correct permission or a narrowly scoped URI grant.

### Deep links, `PendingIntent`, and component export

On apps targeting Android 12 (API 31) or later, components with intent filters must explicitly declare `android:exported`. Choose the value based on whether another app or the system needs to launch that component. Do not treat `exported="true"` as authorization. A payment or account-recovery deep link should validate its route and parameters, then obtain the authoritative amount/account/state from trusted app or server data rather than trusting intent extras.

```xml
<activity
    android:name=".InternalCheckoutActivity"
    android:exported="false" />

<activity
    android:name=".PublicLinkActivity"
    android:exported="true">
    <intent-filter>
        <action android:name="android.intent.action.VIEW" />
        <category android:name="android.intent.category.DEFAULT" />
        <category android:name="android.intent.category.BROWSABLE" />
        <data android:scheme="https" android:host="links.example.com" />
    </intent-filter>
</activity>
```

The public handler still treats every path and parameter as untrusted. Validate the expected scheme/host/path, reject malformed values, and re-authorize sensitive actions. A caller package name or an Activity's calling-activity field is not a universal identity proof for arbitrary launches.

A `PendingIntent` is a delegated token: another app can invoke the operation you created. Make the wrapped `Intent` explicit where possible, scope its action and data, and choose `FLAG_IMMUTABLE` unless the receiver genuinely needs to fill in mutable fields. Immutability blocks modification of the wrapped intent; it does not make an unsafe operation authorized or make its extras truthful.

```kotlin
val openReceipt = PendingIntent.getActivity(
    context,
    receiptRequestCode,
    Intent(context, ReceiptActivity::class.java).apply {
        action = ACTION_OPEN_RECEIPT
        data = receiptUri
    },
    PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
)
```

Use mutable pending intents only for documented cases that require system or receiver fill-in behavior, and constrain what may be supplied. Android 12+ requires developers targeting API 31+ to specify pending-intent mutability.

### Content providers, SQL, and caller-controlled fields

A provider must decide which URIs, columns, rows, and operations a caller may access. Do not concatenate a query parameter, caller-supplied `selection`, or sort string into SQL. Use placeholders for values, allow-list structural choices such as column names, constrain URI patterns, and return only the columns required.

```kotlin
// Safe value binding: userId is data, not part of the SQL syntax.
val cursor = database.query(
    "profiles",
    arrayOf("id", "display_name"),
    "user_id = ?",
    arrayOf(userId),
    null
)
```

For Room, bind a function parameter rather than building SQL text:

```kotlin
@Dao
interface ProfileDao {
    @Query("SELECT id, display_name FROM profiles WHERE user_id = :userId")
    suspend fun findByUserId(userId: String): List<ProfileSummary>
}
```

Parameterized values prevent input from being parsed as SQL syntax; they do not make an arbitrary table name, projection, or `ORDER BY` clause safe. Keep those structural choices under an allow-list. If a provider is internal, set it non-exported. If it is shared, protect reads and writes with the narrowest appropriate permissions and validate every URI route. More on providers and app components: [[android-app-components]].

## Client credentials, integrity signals, and defense in depth

Anything shipped in an APK—including `BuildConfig`, resources, assets, native libraries, and obfuscated strings—can be inspected by a determined user. Obfuscation raises analysis cost; it does not turn a client value into a secret. A public API key may be acceptable if it is restricted by package/signing certificate, API scope, quota, and abuse monitoring. A server credential or unrestricted signing secret must remain on a server. Never embed a production secret and assume R8 or a private repository hides it.

Play Integrity can provide a backend with an integrity signal about an app/device environment and request. The backend must verify and interpret the token, bind it to the action/request, and make a risk-based decision. It is one defense-in-depth signal—not proof that a user is authorized, a guarantee that a request is benign, or a replacement for server-side validation, authentication, rate limits, and fraud controls.

Protect sensitive data in logs, crash reports, backups, exported files, clipboard, screenshots, and memory as well as in the database. Map each data class to a storage lifetime, encryption/key policy, access boundary, deletion rule, and recovery behavior. If a user signs out, a cached credential that remains usable may be a security flaw even when it is encrypted.

## Common mistakes and useful counterexamples

| Shortcut | Why it fails | Better reasoning |
|---|---|---|
| Request every permission at first launch | The user cannot connect a prompt to an action; refusal may block unrelated features | Request one feature's minimum access at the moment it is used and preserve a non-permission path |
| Assume a permission group makes one grant imply another | Groups are an OS dialog aid, not an app contract | Check each permission and handle partial grants |
| Treat `EncryptedSharedPreferences` as the current default | AndroidX Security Crypto APIs were deprecated in stable 1.1.0 and no later release is planned | Use Android Keystore and platform crypto where appropriate, or a maintained solution with a migration plan |
| Store a password or API secret in `BuildConfig` | APK contents are recoverable | Keep server secrets server-side; restrict public client keys and authenticate requests at the backend |
| Show a biometric prompt, then trust a Boolean forever | The prompt alone does not bind a future cryptographic operation or server action | Use a Keystore auth policy and `CryptoObject` when the key use must require authentication; reauthorize server actions |
| Pin one certificate without a rotation strategy | A legitimate certificate change can disconnect every installed client | Use standard TLS by default; pin only with backup, rotation, monitoring, and recovery planning |
| Make an Activity private but trust a deep-link extra from an exported sibling | Export rules do not validate external data | Validate the route and treat all external values as claims, not authority |
| Parameterize a value but concatenate a caller-controlled `ORDER BY` | SQL parameters bind values, not identifiers or syntax | Allow-list the permitted sort columns/directions and bind only data values |
| Use `FLAG_IMMUTABLE` as the only pending-intent defense | It prevents fill-in mutation but does not authorize the operation | Use an explicit, narrowly scoped operation and validate its effects |
| Assume `granted` means “all files/all photos/precise location” | Modern grants may be approximate, selected, one-time, or revoked | Inspect the actual access and adapt the feature to the current scope |

Two counterexamples help separate risks. First, a photo-import feature that launches the system Photo Picker may access one chosen image without broad library permission; asking for all photos is not “more robust,” just more authority. Second, a Keystore key may be non-exportable while a malicious component in the same compromised app process asks the app to decrypt a token. Non-exportability protects key extraction; it does not make every use authorized. Security review asks what each layer guarantees and what happens when the next layer fails.

## Security review checklist

- [ ] For each feature, document the data, operation, trust boundary, and least authority needed.
- [ ] Prefer Photo Picker, document picker, chooser, or URI grant when the user selects a specific item.
- [ ] Declare only permissions the app actually uses; check current status immediately before the protected operation.
- [ ] Request access in context; explain rationale when helpful; keep denial, approximate, partial, and revoked states usable.
- [ ] Request background location and special access only for eligible core features; test the Settings path and target-SDK behavior.
- [ ] Protect secrets at the correct layer: server-only secrets on the server; Keystore-managed keys for local cryptographic operations; explicit backup and key-invalidation behavior.
- [ ] Use authenticated encryption with fresh nonces/IVs and a versioned storage format; do not invent cryptographic algorithms or reuse a GCM IV with one key.
- [ ] Treat biometric callback, Play Integrity, package name, and client-side checks as distinct signals—not universal authorization.
- [ ] Keep exported components minimal; use signature permissions for same-signer IPC when that is the intended trust relationship.
- [ ] Treat intents, URIs, provider selections, extras, and notification actions as untrusted input; validate and authorize at the operation boundary.
- [ ] Keep HTTPS certificate validation enabled; ship no unnecessary cleartext exceptions; pin only with tested rotation/recovery.
- [ ] Avoid sensitive logs, unintended backups, broad external storage access, and stale credentials after logout.
- [ ] Test denial, revocation, one-time expiry, partial grants, low API versions, and malicious/malformed external inputs.

## Self-check

**A user denies camera access. Must the app close?** No. The scanning feature may be unavailable, but the rest of the app should remain usable. Offer an alternate entry method if one exists. If the user later invokes scanning, recheck and explain only when useful.

**A document picker returns a URI. Can the app read every document in that directory?** No. It has the grant the system delegated for that URI, subject to the API and persisted-grant rules. A single URI does not imply broad filesystem access.

**A Keystore key cannot be exported. Can malicious code in the same process use it?** It may be able to request operations if the key's policy permits them. Authentication-bound keys and caller/action authorization narrow that ability; the key's bytes being non-exportable is only one property.

**A BiometricPrompt callback returns success. Has the server authenticated the user?** No. It reports a local authenticator result for that prompt. Server identity and authorization require their own protocol and checks.

**Why can a correctly parameterized SQL query still be unsafe?** Bound values are safe from being parsed as SQL syntax, but caller-controlled table names, projections, sort clauses, row ownership, or unrestricted provider routes can still expose or alter data.

## Connections and further reading

- [[android-app-components]] — Activity, Service, receiver, provider, and exported-component boundaries.
- [[android-data-persistence]] — storage scope, migrations, backup behavior, and persistence choices.
- [[android-process-memory]] and [[android-kernel-extensions]] — process isolation, UID ownership, memory, and SELinux boundaries.
- [[android-networking]] — TLS, HTTP clients, certificates, and transport behavior.
- [[android-notifications]] — notification channels and the user-facing `POST_NOTIFICATIONS` flow.
- [[mobile-security-owasp]] and [OWASP MASVS](https://mas.owasp.org/MASVS/) — a broader mobile-security verification standard and testing route.

The central reading path is: **sandbox/component model → least privilege → in-context request → scoped storage and URI grants → key lifecycle → exported-input validation → network and server controls**. Use this path to review one real feature from its UI request through data use and deletion rather than treating this page as a list of independent tricks.

## Sources and scope

- [Permissions overview and protection levels](https://developer.android.com/guide/topics/permissions/overview), [protection-level reference](https://developer.android.com/reference/android/R.attr#protectionLevel), and [request runtime permissions](https://developer.android.com/training/permissions/requesting)
- [Android security best practices](https://developer.android.com/privacy-and-security/security-best-practices), [security tips](https://developer.android.com/privacy-and-security/security-tips), and [OWASP MASVS](https://mas.owasp.org/MASVS/)
- [Android sandbox](https://source.android.com/docs/security/app-sandbox) and [SELinux](https://source.android.com/docs/security/features/selinux)
- [Location permissions](https://developer.android.com/develop/sensors-and-location/location/permissions) and [background location](https://developer.android.com/develop/sensors-and-location/location/permissions/background); [Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions); [notification permission](https://developer.android.com/develop/ui/views/notifications/notification-permission)
- [Android 10 storage changes](https://developer.android.com/about/versions/10/privacy/changes), [Android 11 permission privacy changes](https://developer.android.com/about/versions/11/privacy/permissions), [Android 14 selected photos/video access](https://developer.android.com/about/versions/14/changes/partial-photo-video-access), [Photo Picker](https://developer.android.com/training/data-storage/shared/photopicker), and [all-files access](https://developer.android.com/training/data-storage/manage-all-files)
- [Android Keystore](https://developer.android.com/privacy-and-security/keystore), [cryptography guidance and deprecated AndroidX Security Crypto APIs](https://developer.android.com/privacy-and-security/cryptography), [Security library release notes](https://developer.android.com/jetpack/androidx/releases/security), and [BiometricPrompt cryptography](https://developer.android.com/identity/sign-in/biometric-auth)
- [Network Security Configuration](https://developer.android.com/privacy-and-security/security-config) and [cleartext communication risk](https://developer.android.com/privacy-and-security/risks/cleartext-communications)
- [`android:exported`](https://developer.android.com/privacy-and-security/risks/android-exported), [permission elements](https://developer.android.com/guide/topics/manifest/permission-element), [PendingIntent mutability](https://developer.android.com/privacy-and-security/risks/pending-intent), [ContentProvider guidance](https://developer.android.com/guide/topics/providers/content-provider-creating), and [Play Integrity](https://developer.android.com/google/play/integrity/overview)

Platform behavior depends on Android release, target SDK, declared permissions, device policy, and user choice. The linked Android/OWASP material was checked on 2026-11-06. This chapter teaches application-level defensive design; it does not certify an app, replace Play policy review, or claim that encryption, biometrics, pinning, or integrity attestation is sufficient by itself.
