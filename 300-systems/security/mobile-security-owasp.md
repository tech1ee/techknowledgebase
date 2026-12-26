---
title: "OWASP Mobile Top 10 (2024): Mobile Client Threat Model & Mitigations"
created: 2026-07-25
modified: 2026-12-26
type: concept
status: published
lang: en
tags:
  - topic/security
  - topic/mobile
  - owasp
  - type/concept
  - level/intermediate
prerequisites:
  - "security-fundamentals.md"
related:
  - "mobile-security-masvs.md"
  - "mobile-app-protection.md"
  - "security-api-protection.md"
primary_sources:
  - title: "OWASP Mobile Top 10 (2024 Final Release)"
    url: "https://owasp.org/www-project-mobile-top-10/"
    accessed: "2026-12-26"
  - title: "OWASP Mobile Application Security (MAS)"
    url: "https://mas.owasp.org/"
    accessed: "2026-12-26"
---

# OWASP Mobile Top 10 (2024): Mobile Client Threat Model & Mitigations

A mobile app runs inside an **untrusted physical device owned by the user—or an attacker**. Unlike a backend server locked inside your cloud VPC, anyone can decompile an `.apk` or `.ipa`, attach Frida to hook runtime functions, intercept network requests via a local proxy, or inspect unencrypted local files on a rooted/jailbroken phone. The **OWASP Mobile Top 10 (2024)** catalogs the ten highest-impact mobile vulnerability classes across iOS and Android.

---

## Complete OWASP Mobile Top 10 (2024) Matrix

| ID | Risk Category | Common Real-World Mistake | Concrete Engineering Defense |
|---|---|---|---|
| **M1** | **Improper Credential Usage** | Hardcoding backend API keys, OAuth client secrets, or Firebase admin keys inside app binaries/config | Never embed privileged secrets in client code; authenticate users with OAuth 2.0 + PKCE (RFC 7636) and proxy third-party paid APIs through your own backend |
| **M2** | **Inadequate Supply Chain Security** | Blindly pulling ad/analytics SDKs or unverified Gradle/SPM dependencies into production releases | Lock dependency versions + checksums; audit third-party SDK permissions and network calls; sign releases inside hardened CI/CD |
| **M3** | **Insecure Authentication / Authorization** | Enforcing subscription paywalls or admin checks only in client UI; bypassing local biometrics via Frida hook | Enforce every access decision on the **backend server**; bind local biometrics to a hardware-backed Keychain/Keystore cryptographic key (`CryptoObject` / `SecAccessControl`) rather than a boolean `if (authOk)` |
| **M4** | **Insufficient Input / Output Validation** | Unvalidated Deep Links / Universal Links, exported Android Intents, or WebView `javascript:` URLs | Strictly allowlist deep-link hosts/paths/parameters; disable unnecessary WebView JS bridges and file access (`setAllowFileAccess(false)`) |
| **M5** | **Insecure Communication** | Cleartext HTTP endpoints, disabling TLS cert verification in debug builds that leak to prod, missing ATS/Network Security Config | Enforce HTTPS/TLS 1.3 via iOS ATS and Android `network_security_config.xml`; never trust user-installed CAs in release builds |
| **M6** | **Inadequate Privacy Controls** | Logging PII/tokens to `Logcat`/`NSLog`, leaking sensitive fields into OS background app snapshots, excessive tracking | Strip PII from telemetry/crash reports; mask sensitive screens on backgrounding; request minimal runtime permissions with clear user consent |
| **M7** | **Insufficient Binary Protections** | Shipping unstripped debug symbols or unobfuscated proprietary logic in high-risk apps | Enable R8/ProGuard shrinking & symbol stripping; for banking/fintech, layer server-verified attestation ([Mobile App Protection](mobile-app-protection.md)) |
| **M8** | **Security Misconfiguration** | `android:debuggable="true"`, unintended `android:exported="true"` activities/receivers, permissive backup flags (`allowBackup`) | Enforce automated CI manifest/Info.plist linters; disable cloud backup of sensitive local stores |
| **M9** | **Insecure Data Storage** | Storing JWTs, PINs, or PII in plain `SharedPreferences`, `UserDefaults`, SQLite, or clipboard | Store tokens/keys exclusively in **iOS Keychain** (with `kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly`) and **Android Keystore + Google Tink** (`androidx.security:security-crypto` / `EncryptedFile` is deprecated) |
| **M10** | **Insufficient Cryptography** | Rolling custom crypto, using ECB mode, hardcoded AES keys, or weak PRNGs | Use platform-standard AEAD (`AES-256-GCM` via Apple CryptoKit / Google Tink) with hardware-backed keys (Secure Enclave / StrongBox) |

---

## The Golden Rule of Mobile Security

**Treat every mobile client as an untrusted public caller.** Client hardening (obfuscation, attestation, pinning) raises attacker cost, but **data authority, billing checks, rate limits, and object authorization must always live on the backend**.

---

## Sources & Further Reading

- **[OWASP Mobile Top 10 (2024)](https://owasp.org/www-project-mobile-top-10/)** — Official risk definitions and mobile architecture guidance.
- **[OWASP MASVS v2.1 & MASTG](mobile-security-masvs.md)** — Formal verification standard and concrete test cases for iOS and Android.
- **[Mobile App Protection](mobile-app-protection.md)** — Deep dive into Play Integrity, App Attest, RASP, and pinning trade-offs.
