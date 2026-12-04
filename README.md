## Status
As of December 2026, Transfermarkt no longer returns usable pages
to automated requests (the site responds without the expected
content), so the scraping-based commands currently don't return
data. The screenshots below are from when the bot was working.


## Demo
Screenshots from when the bot was running (July 2025):

![Player profile command](screenshots/profile-command.png)
*`/profile pedri` returns position, club, nationality, and birthday as an embed.*

![Club profile command](screenshots/club-command.png)
*`/club barcelona` returns country, market value, squad size, and stadium as an embed.*

![Current Rumors command](screenshots/rumors-command.png)
*`/rumors` returns a live list of current transfer rumors as an embed.*

![Welcome message](screenshots/welcome-command.png)
*`/welcome` returns a welcome message containing a list of all the commands as an embed.*

To make it work again, the data layer could be moved to an API
(e.g. API-Football) instead of scraping.


## Commands
- `/profile [player]`: player position, club, nationality, and birthday
- `/club [name]`: country, market value, squad size, and stadium
- `/rumors`: live list of current transfer rumors
- `/hol`: "Higher or Lower" game where you guess whether the next player's market value is higher or lower, using buttons
- `/welcome`: lists all commands