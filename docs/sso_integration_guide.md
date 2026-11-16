# CampusRecover — University Single Sign-On (SSO) Integration Specification

## 1. Overview & Policy

CampusRecover is designed to integrate seamlessly with higher-education Identity Providers (IdP). To maintain architectural security and integrity:
1. **Separation of Environments:** Local development operates using isolated campus email and bcrypt-hashed password authentication.
2. **No Invented Credentials:** In strict compliance with security standards, this repository **does not invent** fake Chandigarh University or other institutional identity-provider endpoints, client secrets, tenant IDs, or assumed domains.
3. **Configuration-Pending State:** When official institutional metadata is absent from the deployment environment, the application surfaces a standardized configuration-pending status (`/auth/sso`) detailing exactly what University IT administrators must authorize.

---

## 2. Identity Provider (IdP) Requirements for University IT

To link CampusRecover to the campus central identity directory (e.g. **Microsoft Entra ID / ADFS**, **Google Workspace SAML**, or **Shibboleth / InCommon Federation**), University IT must provision an enterprise application registration.

### A. Application Registration Parameters
| Parameter | Value / Setting | Notes |
| :--- | :--- | :--- |
| **Application Name** | `CampusRecover — Lost & Found System` | User-facing consent display name |
| **Application Type** | Web Application (Confidential Client) | Server-side authorization flow |
| **Sign-on Protocol** | OpenID Connect 1.0 (recommended) or SAML 2.0 | RFC 6749 / OIDC Core 1.0 |
| **Authorized Redirect / Callback URI** | `https://<campus-domain>/auth/sso/callback`<br>Local dev: `http://127.0.0.1:5000/auth/sso/callback` | Strict exact string matching |
| **Token Endpoint Auth Method** | `client_secret_post` or `client_secret_basic` | Required for authorization code exchange |
| **Audience / Entity ID** | `https://<campus-domain>/auth/sso` | Standard SP entity identifier |

### B. Required Scopes & Claims
The Identity Provider must release the following standard claims upon consent:

1. **`openid`** — Subject identifier (`sub`) uniquely identifying the student/staff member.
2. **`email`** — Verified university email address (used as the primary account key in `User.email`).
3. **`profile`** — Full display name (`name` or combination of `given_name` and `family_name`).
4. **`affiliation`** *(Optional)*: `student` or `staff`.

> [!IMPORTANT]
> **Administrative Role Separation:**
> SSO login CANNOT automatically grant administrative (`admin`) privileges. Even if an IdP token contains administrative claims, CampusRecover strictly assigns standard campus user access (`role='student'` or `'staff'`). Administrative privileges are managed strictly through authorized local admin controls and development CLI bootstrapping to prevent privilege escalation.

---

## 3. University IT Team Provisioning Checklist

Before enabling University SSO, the University IT team must supply the following items:

- [ ] **1. Identity Provider Protocol:** Confirmation of whether OIDC 1.0 (recommended) or SAML 2.0 will be utilized.
- [ ] **2. Application Registration:** Registration of CampusRecover as an Enterprise Web App in the university identity tenant (e.g. Microsoft Entra ID / Azure AD, Google Workspace, or Shibboleth).
- [ ] **3. Authorized Callback / Redirect URI:** Registration of `https://<campus-domain>/auth/sso/callback` (and `http://127.0.0.1:5000/auth/sso/callback` for dev/staging).
- [ ] **4. User Claims Release:** Configuration of user claims: `openid`, `email`, and `profile` (name).
- [ ] **5. Allowed Email Domains:** Confirmation of approved campus email domains for validation in `ALLOWED_EMAIL_DOMAINS`.
- [ ] **6. Production Credentials:** Provisioning of `UNIVERSITY_SSO_CLIENT_ID`, `UNIVERSITY_SSO_CLIENT_SECRET`, and `UNIVERSITY_SSO_METADATA_URL` directly to server environment variables.
- [ ] **7. Privilege Boundary Agreement:** Formal acknowledgement that campus administrative privileges are assigned through local lost-and-found oversight and cannot be self-asserted or granted automatically via SSO.

---

## 4. Environment Variables Configuration

Once University IT authorizes and registers the application, the following environment variables must be populated in the production `.env` file (or Azure App Service Configuration):

```bash
# Enable the University SSO pipeline
UNIVERSITY_SSO_ENABLED=True

# Display name of the identity provider (e.g. "Chandigarh University Single Sign-On" or "Campus Login")
UNIVERSITY_SSO_PROVIDER_NAME="Campus Central SSO"

# OIDC Discovery Document URL (e.g. https://login.microsoftonline.com/<tenant-id>/v2.0/.well-known/openid-configuration)
# OR SAML Metadata XML URL
UNIVERSITY_SSO_METADATA_URL="https://idp.university.edu/.well-known/openid-configuration"

# Client ID / Application ID provided by IT
UNIVERSITY_SSO_CLIENT_ID="<assigned-application-client-id>"

# Client Secret generated in the identity portal (store securely; never commit to git)
UNIVERSITY_SSO_CLIENT_SECRET="<assigned-client-secret>"
```

---

## 5. Security & Compliance Safeguards

- **No Passwords Logged or Displayed:** User passwords are never accepted, echoed, or logged from SSO responses. Accounts provisioned via SSO receive an unguessable cryptographic token hash, preventing password brute-force.
- **Admin Privilege Escalation Protection:** SSO assertions cannot grant the `admin` role.
- **State Parameter & Anti-Forgery:** The SSO authorization URL initiates an ephemeral cryptographic state token stored in the user's session and verified upon return to `/auth/sso/callback` to prevent Cross-Site Request Forgery (CSRF).
- **Transport Security:** Production callback URLs require HTTPS / TLS 1.3.
- **Data Minimization:** CampusRecover only requests email, name, and affiliation. It does not solicit or store national IDs, bank accounts, or identity card scans.
