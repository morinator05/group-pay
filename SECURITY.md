# Security

## Scope

- GroupPay is for sharing, determining and coordinating who spent how much in a group, and who owes how much to whom.

## Intended users

- Small groups of up to about 30 people.
- Everyone knows each other, but they don't trust each other 100%.

## Security requirements

- **R-01 Trust mode off:** Users can only add or modify their own spendings. Nobody can betray or steal from others.
- **R-02 Trust mode on:** Participants trust each other and can add or modify spendings for others in their group, so only one device is needed at a time.
- **R-03 Login:** Users log in with a username and password.
- **R-04 Password guessing:** Repeated failed logins are blocked or slowed down.
- **R-05 Not logged in:** The API gives away as little as possible, for example not whether a username exists.
- **R-06 Errors:** Error messages are meaningful, so users know what happened, but don't reveal internal details.
