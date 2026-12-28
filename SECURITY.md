# Security

## Scope

- GroupPay is for sharing, determining and coordinating who spent how much in a group, and who owes how much to whom.

## Intended users

- Small groups of up to about 30 people.
- Everyone knows each other, but they don't trust each other 100%.

## Assets

- **Files of the users:** receipt screenshots and profile pictures
- **Data of the users:** accounts, passwords, spendings, balances, settlements and group memberships
- **The API:** login tokens, the trust mode setting and the service itself

## Security requirements

- **R-01 Trust mode off:** Users can only add or modify their own spendings. Modifying the data or the balance of others gets 403.
- **R-02 Trust mode on:** Participants trust each other and can add or modify spendings for others in their group, so only one device is needed at a time. Only the group owner can turn it on; other members get 403.
- **R-03 Login:** Users log in with a username and password. Requests for group data without a valid login get 401 and no data.
- **R-04 Password guessing:** After 5 failed logins, the account has to wait 15 minutes. Tries during that time get 429.
- **R-05 Not logged in:** An unknown username and a wrong password get the same 401 answer.
- **R-06 Errors:** Error messages are meaningful, so users know what happened, but never contain stack traces, file paths or SQL.
- **R-07 Separate groups:** Only members can read or change the data of a group, including its receipts. Other logged-in users get 403.
- **R-08 Uploads:** Only images up to 5 MB are accepted. Larger files get 413, other file types get 422. The server chooses the file name.
- **R-09 Input:** User input is never run as SQL or code. SQL in the login fields gets 401.
- **R-10 Outgoing calls:** Webhooks only go to public HTTPS addresses, and currencies only come from a fixed list. Anything else gets 422.
- **R-11 Secrets:** Passwords and keys are never in the code, only in `.env`, which is not committed. A Gitleaks scan of the current code finds nothing.
