# Django Unchained — Bounty Board

*A REST API for a frontier town's bounty office, built with Django + Django REST Framework + SimpleJWT.*

> ⚠️ Before you submit: rename this repo folder from `django-unchained` to
> `<your-rollno>-django-unchained` as required by the assignment.

## Which frontier I picked

**🎯 Bounty Board.** I run the town's bounty office. Every `Bounty` object is a wanted poster:

- `target_name` — the outlaw's name
- `reward` — the price on their head
- `status` — `"wanted"` (still on the loose) or `"captured"` (brought in)
- `location` — last known whereabouts (extra flavor field)
- `danger_level` — how dangerous the office rates them (extra flavor field)

## Project layout

```
your-rollno-django-unchained/
├── manage.py
├── requirements.txt
├── bounty_project/        # Django project (settings, root urls)
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── bounties/               # The app - everything Bounty-related
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   ├── permissions.py
│   ├── exceptions.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
└── README.md
```

## Running it locally

```bash
git clone <your-repo-url>
cd your-rollno-django-unchained
python -m venv venv
source venv/bin/activate        # venv\Scripts\activate on Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

No Docker, no Redis, no external services — the API's cache (see below) is
Django's built-in in-process `LocMemCache`, so `runserver` alone is enough
to boot everything, bonus features included.

Optional, if you want to poke around in `/admin/`:

```bash
python manage.py createsuperuser
```

## Endpoints

| Method | Path | Auth | Notes |
|---|---|---|---|
| POST | `/api/auth/register/` | none | `{"username": "...", "password": "..."}` (`email` optional) |
| POST | `/api/auth/login/` | none | Returns `{"access": "...", "refresh": "..."}` |
| POST | `/api/auth/refresh/` | none | `{"refresh": "..."}` → new `access` token |
| GET | `/api/bounties/` | JWT | List *your* bounties |
| POST | `/api/bounties/` | JWT | Create a bounty (you become the owner) |
| GET | `/api/bounties/<id>/` | JWT + ownership | Retrieve one bounty |
| PUT/PATCH | `/api/bounties/<id>/` | JWT + ownership | Update one bounty |
| DELETE | `/api/bounties/<id>/` | JWT + ownership | Delete one bounty |

Auth header for all `/api/bounties/...` calls: `Authorization: Bearer <access token>`.

## How I approached the defense

**Access control.** `BountyListCreateView`/`BountyDetailView` filter their
queryset down to `Bounty.objects.filter(owner=request.user)` *before*
anything else happens. That means asking for someone else's bounty ID
returns a plain `404`, not a `403` — the API never even confirms that ID
exists for another user. I also kept an `IsOwner` object-level permission
class as a second, independent check, so if the queryset filtering ever
gets loosened by a future edit, ownership is still enforced.

**Malformed / hostile input.** Every field is validated explicitly in
`BountySerializer` (`target_name` can't be blank or absurdly long, `reward`
can't be negative or unreasonably huge, `status` must be `wanted` or
`captured`). Passwords go through Django's built-in
`validate_password()` (minimum length, not a common password, not fully
numeric, not too close to the username) instead of trusting the client.
Unhandled errors are caught by a custom `EXCEPTION_HANDLER`
(`bounties/exceptions.py`) so a bug never leaks a stack trace to the
client — `DEBUG` is also off for the same reason.

**Request bursts.** DRF throttling is on globally (`anon`: 20/min, `user`:
60/min), and the three auth endpoints (`register`, `login`, `refresh`) use
a much tighter `auth` scope (5/min) since those are exactly the endpoints a
brute-force or credential-stuffing attack would hammer.

**Information leaks.** Beyond the 404-not-403 behavior above: `DEBUG=False`
with a custom exception handler (no stack traces), passwords are
`write_only` and never echoed back, and the cache (below) is keyed
per-user so one user's list can never be served out of another user's
cache slot.

## Bonus features attempted

### Rate limiting

Implemented with DRF's built-in throttle classes (no external package):

- Global defaults in `settings.py`: `AnonRateThrottle` (20/min) and
  `UserRateThrottle` (60/min) apply to every view automatically.
- `RegisterView`, `ThrottledTokenObtainPairView` (login), and
  `ThrottledTokenRefreshView` (refresh) override this with a dedicated
  `ScopedRateThrottle` at `5/min` — these are thin subclasses around
  SimpleJWT's own views, just to attach the tighter throttle.

### Caching (with invalidation)

`GET /api/bounties/` is cached per-user with Django's `LocMemCache`
(60 second TTL) — see `BountyListCreateView.list()` in `bounties/views.py`.
Key format: `bounty_list:user:<id>`, so caches never cross between users.

Invalidation: the cache key for a user is explicitly deleted (`cache.delete(...)`)
in `perform_create` (list view), `perform_update`, and `perform_destroy`
(detail view) — i.e. every write for that user busts *only that user's*
cached list, so the very next `GET` after a write always hits the database
and repopulates the cache with fresh data. No stale reads.

## A note on how I built this

I'm a beginner working through this assignment from the course's own
Django/DRF/JWT resources (Traversy crash course, CS50W's ORM lecture, the
DRF quickstart, and the SimpleJWT guides), so the code is written and
commented the way I'd want it explained to me — plain language over
cleverness, and comments next to the trickier bits (the ownership
filtering, the cache key scheme, the exception handler) explaining *why*
they're there, not just what they do.
