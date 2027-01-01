# Frontend Design

The booking page matters most, so it comes first. Anyone can see the free times.
You only need to log in when you want to book.

![Booking page](images/booking-desktop-light.png)

## The combs

I didn't want the booking page to look like a template. So every barber is a comb, and
every tooth is a quarter of an hour. Long teeth are free, short ones are not. The API
already works in steps of 15 minutes, so it fits.

On a phone the teeth would be too thin for a thumb. There you see one barber at a time,
with one row for each hour.

![Booking page on a phone](images/booking-phone.png)

## Swedish, English and dark mode

The site starts in Swedish, with a switch to English and another one for dark mode.

![Dark mode](images/booking-desktop-dark.png)

## How it's built

React and TypeScript, built with Vite, in the `frontend/` folder. FastAPI is still the
only backend, so the booking rules stay in one place.

The login token will be in an HttpOnly cookie. JavaScript can't read it there, which is
safer than localStorage.

## Still missing in the API

- Login with a cookie, and logging out
- A list of the customer's own bookings
- The customer's name in the barber's schedule (now it's only an id)
- English names for the services
- Searching for a customer by name, for people who call to book
