# Learn hacking legally

**One rule:** only test systems you own, or systems whose owner gives written permission. A bug bounty programme is that
permission, and only for the exact sites and methods its scope lists. Read the law where you are too.

## Start

```bash
./server add lab
```

Open **Hacking lab** on the homepage. It is OWASP Juice Shop: a fake shop full of real security holes. It resets when the
container is recreated, so you can't break anything that matters. Don't reuse a real password in it.

## Path

1. **Weeks 1 and 2: how the web works.** Requests, cookies, sessions. Read everything in your browser's Network tab.
2. **Weeks 3 to 8: [PortSwigger Web Security Academy](https://portswigger.net/web-security).** Free. Do access control, authentication,
   SQL injection and cross-site scripting. Try each idea on Juice Shop.
3. **Then: write reports.** For each hole: what it is, exact steps, what an attacker gains, how to fix it. This is what bounties pay for.
4. **Only then: a real programme.** Choose one with a wide scope and a clear safe-harbour text. Expect weeks without a valid find.

It is a skill to build, not quick income.

## Protect this server

- Turn on two-step verification for the account you use to log in to Tailscale. That account is the key to the house.
- Never use Tailscale Funnel or router port forwarding for this server.
- Turn the lab off when you are not using it: `./server remove lab`
- Update once a month: `./server update`, and `sudo apt update && sudo apt upgrade` when you are at home.
