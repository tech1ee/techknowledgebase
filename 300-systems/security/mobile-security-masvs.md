---
title: "OWASP MASVS v2.1 & MASTG: Mobile Security Verification Standard"
created: 2026-07-25
modified: 2026-12-26
type: reference
status: published
lang: en
tags:
  - topic/security
  - topic/mobile
  - owasp
  - type/reference
  - level/intermediate
prerequisites:
  - "mobile-security-owasp.md"
related:
  - "mobile-app-protection.md"
  - "security-fundamentals.md"
primary_sources:
  - title: "OWASP MASVS v2.1 — Mobile Application Security Verification Standard"
    url: "https://mas.owasp.org/MASVS/"
    accessed: "2026-12-26"
  - title: "OWASP MASTG — Mobile Application Security Testing Guide"
    url: "https://mas.owasp.org/MASTG/"
    accessed: "2026-12-26"
  - title: "OWASP MASWE — Mobile Application Security Weakness Enumeration"
    url: "https://mas.owasp.org/MASWE/"
    accessed: "2026-12-26"
---

# OWASP MASVS v2.1 & MASTG: Mobile Security Verification Standard

While the [OWASP Mobile Top 10](mobile-security-owasp.md) raises awareness of top risks, **OWASP MASVS v2.1** is the formal, auditable specification defining **what security controls a mobile app must meet**, paired with **MASTG** (how to verify each control on iOS and Android) and **MASWE** (the weakness catalog mapping bugs to controls).

---

## 1. The Eight MASVS v2.1 Control Groups

| Control Group | Core Verification Goal | Key Concrete Checks (iOS & Android) |
|---|---|---|
| **MASVS-STORAGE** | Sensitive data never leaks through local storage, backups, logs, caches, or UI snapshots | No tokens in `UserDefaults`/`SharedPreferences`; Keychain/Keystore hardware-backed keys; mask app switcher previews; exclude sensitive DBs from iCloud/Auto Backup |
| **MASVS-CRYPTO** | Cryptographic primitives are modern, properly keyed, and tied to hardware when available | AES-256-GCM / ChaCha20-Poly1305; secure OS CSPRNG; no hardcoded keys; biometric gating bound to cryptographic key unlock (`SecAccessControl` / `BiometricPrompt` + `CryptoObject`) |
| **MASVS-AUTH** | Authentication and session revocation are authoritative on the backend | Short-lived access tokens + refresh rotation; OAuth 2.0 + PKCE; server invalidates refresh sessions on logout/password reset |
| **MASVS-NETWORK** | All traffic uses verified modern TLS without accidental bypasses | Strict iOS ATS & Android Network Security Config; TLS 1.2/1.3 only; valid hostname & chain verification; optional pinning for high-risk endpoints with safe rotation |
| **MASVS-PLATFORM** | IPC, Deep Links, WebViews, and permissions enforce least privilege | Verified Universal Links / Android App Links; non-exported internal components; locked-down WebViews (`allowFileAccess = false`, origin allowlists) |
| **MASVS-CODE** | Release binaries, dependencies, and build pipelines are clean and reproducible | Signed release artifacts; automated SCA/SBOM scanning; debug flags/test menus stripped in release builds; memory/exception safety |
| **MASVS-RESILIENCE** | High-risk apps resist reverse engineering, tampering, and automated abuse | Server-verified **Play Integrity** / **App Attest**, code shrinking/obfuscation, integrity & anti-hooking signals (layered defense-in-depth, never sole trust) |
| **MASVS-PRIVACY** *(native in v2.1)* | User data collection follows consent, minimization, and transparency | Explicit consent for tracking/analytics; minimal permission scope; zero unauthorized PII exfiltration to third-party SDKs |

---

## 2. Selecting OWASP MAS Security Profiles (`MAS-L1`, `MAS-L2`, `MAS-R`, `MAS-P`, `MAS-EUDIW`)

Avoid blindly applying maximum banking controls to a simple utility app—scope controls to risk using the five official OWASP MAS profiles:

- **`MAS-L1` (Standard Security):** Baseline security hygiene required for **every** production mobile app (storage, crypto, TLS, auth, platform hygiene, build integrity).
- **`MAS-L2` (Defense-in-Depth):** For apps handling sensitive financial, healthcare, or enterprise data (adds stricter cryptographic hardware binding, step-up authentication, network hardening, and rigorous threat modeling).
- **`MAS-R` (Resilience):** Additive layer for apps facing active reverse-engineering, fraud, or anti-cheat adversaries (combines binary hardening with server-verified device & app attestation).
- **`MAS-P` (Baseline Privacy):** Dedicated privacy profile covering `MASVS-PRIVACY` requirements—user consent, data minimization, and safe handling of PII and third-party telemetry.
- **`MAS-EUDIW` (EU Digital Identity Wallet):** Specialized regulatory profile extending MASVS for European Digital Identity Wallet compliance.

---

## Sources & Further Reading

- **[OWASP MASVS v2.1](https://mas.owasp.org/MASVS/)** — Official requirement IDs for engineering checklists and vendor security audits.
- **[OWASP MASTG](https://mas.owasp.org/MASTG/)** — Step-by-step static and dynamic testing recipes for Android and iOS.
- **[Mobile App Protection](mobile-app-protection.md)** — Practical implementation guide for `MAS-R` attestation and anti-tampering.
