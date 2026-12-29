# Security Design

## Goals
- Only logged-in users can reach personal data.
- Every user can do exactly what their role needs, and nothing more.
- Passwords and secrets never appear in the code, the database or the logs.

## Users and roles

A new `users` table holds login accounts. It is linked to the existing
domain tables instead of replacing them, so the business rules stay untouched.

| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| email | text | Not null, unique, used to log in |
| password_hash | text | Not null, Argon2 hash, never the password itself |
| role | text | Not null, one of: owner, barber, customer |
| barber_id | integer | Foreign key → barbers.id, set only for role barber |
| customer_id | integer | Foreign key → customers.id, set only for role customer |
| is_active | boolean | Not null, default true |

Rule: a barber account must point to a barber, a customer account to a customer,
and an owner account to neither.

## How accounts are created
- **Customer:** registers themselves through `POST /auth/register`.
  This creates the customer and the account together.
- **Barber:** the owner creates the account and links it to an existing barber.
- **Owner:** created once with a command-line script on the server.
  There is no public way to become owner.

## Login
1. The client sends email and password to `POST /auth/login`.
2. The server checks the password against the stored hash.
3. On success it returns an access token (JWT) valid for 30 minutes.
4. The client sends it with every request: `Authorization: Bearer <token>`.

The token contains only the user id, the role and the expiry time.
No name, email or phone: anyone holding a token can read what is inside it.

A failed login always answers "Invalid email or password", whether the email
exists or not, so nobody can use the login form to find out who has an account.

## Secrets
- The token signing key (`JWT_SECRET`) lives in `.env`, never in Git.
- CI uses its own throwaway key.

## Who can do what

| Action | Public | Customer | Barber | Owner |
|---|---|---|---|---|
| Health check, list active services | ✅ | ✅ | ✅ | ✅ |
| Register, log in | ✅ | | | |
| See active barbers and their weekly hours | ✅ | ✅ | ✅ | ✅ |
| Search free start times | ✅ | ✅ | ✅ | ✅ |
| See barbers' phone numbers and inactive barbers | | | | ✅ |
| See a barber's days off | | | Own only | ✅ |
| Set working hours and days off | | | | ✅ |
| Add, deactivate barbers | | | | ✅ |
| Add services, change prices, deactivate | | | | ✅ |
| List all customers | | | | ✅ |
| See or update a customer | | Own only | | ✅ |
| Book an appointment | | For themselves | | ✅ |
| See an appointment | | Own only | Own only | ✅ |
| List a barber's appointments | | | Own only | ✅ |
| Complete, mark no-show | | | Own only | ✅ |
| Cancel | | Own only | Own only | ✅ |
| See the earnings report | | | Own only | ✅ |

"Own only" means the server checks that the appointment or customer belongs
to the logged-in user. Asking for someone else's gives 404, not 403, so the
answer doesn't even confirm that it exists.

## Errors
- **401:** no token, or an invalid or expired token.
- **403:** logged in, but the role isn't allowed to do this.
- **404:** the item doesn't exist, or belongs to someone else.

## Not in this phase
- Password reset and email verification
- Refresh tokens (users log in again after 30 minutes)
- Limiting login attempts (protection against password guessing)

These are needed before real customers use the system, and are planned for later.
