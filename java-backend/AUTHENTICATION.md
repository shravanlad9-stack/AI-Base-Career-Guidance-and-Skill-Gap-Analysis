# Authentication migration

## Existing Flask behavior

- Registration uses `full_name`, `email`, `password`, `confirm_password`, and optional `phone`. It validates the name, the same email pattern used here, an eight-character password minimum, and matching password confirmation.
- New accounts use the email local part as `users.username`, `users.role='student'`, and create a `profiles` row in the same transaction. Registration activity is recorded in `activity_logs`.
- There is no separate admin table or admin credential store. Admins use `users.role='admin'` and the same login form. `/admin/login` is available as a route for admin entry and presents the preserved login page.
- Flask accepts Werkzeug scrypt/PBKDF2 password hashes and has a legacy literal-password comparison fallback. It rejects inactive users, stores identity in the session, logs admin sign-ins, redirects admins to `/admin/dashboard` and students to `/dashboard`, and clears the session on logout.

## Spring implementation

- `AuthController` binds the existing form field names and renders the copied Jinja pages. `AuthService` owns validation, duplicate checks, user/profile insertion, and activity logging.
- Registration always creates the schema's `student` role. A database unique constraint remains the final duplicate guard. Passwords of up to 72 UTF-8 bytes use BCrypt directly; longer passwords use SHA-256 prehashing followed by BCrypt so BCrypt does not silently truncate them.
- `CredentialPasswordEncoder` verifies BCrypt, Werkzeug scrypt, Werkzeug PBKDF2, and the legacy literal values already present. Newly registered credentials are BCrypt-based. A legacy literal value is replaced with a BCrypt-based hash after successful authentication.
- `DatabaseUserDetailsService` looks up the account by email, maps the existing enum values to `ROLE_STUDENT` and `ROLE_ADMIN`, and rejects inactive accounts. `ActiveAccountFilter` rechecks active status on each authenticated request to match Flask behavior and invalidates a deactivated account's session.
- `/admin/**` and `/api/admin/**` require `ROLE_ADMIN`; an ordinary authenticated user receives 403. Anonymous admin requests go to the shared login page with a safe admin return path. The custom success handler rejects admin return paths for non-admin users.
- The application uses servlet sessions with session ID migration. Logout is a POST guarded by CSRF and invalidates the session. The copied base navbar and admin profile shortcut keep their existing button styling while submitting that POST.
- Invalid-credential failures use a generic message and keep the email temporarily in the session, not in the redirect URL.

## Verification

`CredentialPasswordEncoderTest` covers BCrypt, Werkzeug scrypt/PBKDF2, long-password handling, and legacy literal upgrade. `AuthSecurityIntegrationTest` covers registration, duplicate email, user and admin login, password rejection, role-protected dashboard paths, inactive-account login/session invalidation, and logout. The database integration tests refuse DML unless `SELECT DATABASE()` ends in `_test`.

The suite has not run in this environment: Java 21 and Maven are unavailable (only Java 8 is installed). Run `mvn test` from `java-backend` with a JDK 21 installation and a schema-compatible test database whose name ends in `_test`. Until that passes, no subsequent migration module should be started.

The existing dashboard paths render the preserved Flask templates. Loading their metrics and feature data remains outside this authentication migration and will be implemented in its own module.
