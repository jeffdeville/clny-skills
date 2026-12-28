# Pull requests

## PR 01

**Catalog search: match words in any order, and find by ISBN**

Search only worked when you typed part of a title or author exactly, so "stones
river" found nothing. Each word is now matched on its own against title and
author, and an ISBN goes straight to the book. Results are still capped at 50 and
sorted by title. I capped the query at 10 words to keep the SQL small. New tests
cover word order, ISBN formats and wildcard characters.

## PR 02

**Let managers see a member's charges and waive a fine**

The desk keeps getting asked to cancel fines and today someone has to edit the
database. This adds a statement of charges for a member and an endpoint to waive a
fine with a reason. A waiver is a new row that points at the fine, records who did
it, can only happen once and never puts the account in credit. No migration
needed, `reverses_id` is already there. API docs and tests included.

## PR 03

**Rewrite the borrowing page as questions and answers**

The desk prints this page as a leaflet and people were not finding what they
needed. Same rules, reordered under the questions members ask, plus a small table
of what a late item costs.

## PR 04

**Lend DVDs and magazines for 7 days**

Agreed with the library manager: short formats go out for a week, everything else
stays at 21 days. Renewals use the same period as the first loan. Loans that are
already out keep their due date. Borrowing page updated.

## PR 05

**Tests for queue order, renewal limits and the shelf page**

We had one test for the hold queue and none for the shelf page. This adds two test
files covering the order copies are handed out, keeping your place when a copy is
withdrawn, the two renewal limit, and labels and escaping on the shelf page. No
application code changes.

## PR 06

**Send one due-soon email per member**

Members with several items due on the same day were getting one email for each.
This groups them into a single email that lists the titles. A single item reads the
same as before. Members are now fetched in one query, which takes the nightly job
from a query per loan to two in total. Running the job twice still sends nothing
new.

## PR 07

**Retry book metadata lookups**

The metadata service drops a few requests most mornings and managers have to submit
the form again. Lookups now try up to 3 times on timeouts, dropped connections and
502, 503 or 504. I brought the timeout down from 5 to 3 seconds so the worst case is
about 10 seconds. The lookup runs before the database transaction, so waiting does
not hold a lock. Payments are not touched.

## PR 08

**Shelf beta: card grid, dark mode and better contrast**

Feedback from the shelf beta group. Cards sit in a grid on wide screens, the amber
and red labels now meet contrast guidelines, and the page follows the system dark
mode. Markup and CSS only, still behind `shelf_beta`.

## PR 09

**Close the hold queue when the last copy is withdrawn**

If we withdraw the only copy of a book, the people waiting for it stay in the queue
for ever and nobody tells them. Withdrawing the last copy now cancels the waiting
holds and emails each member. The desk response includes how many holds were
cancelled so staff can see what happened. Tests cover the last copy and a book with
a copy still left.

## PR 10

**Document restoring a backup and API status codes**

We practised a restore last week and had to work it out as we went. This writes down
the steps and what to check afterwards. Also adds a table of error statuses to the
API page, and the missing `--db` argument in the release steps.

## PR 11

**Add a stocktake report command**

The stock team needs figures before the yearly count. `python -m lending.jobs
stocktake` prints copies by format and status, then a list of copies more than 60
days overdue. It only reads, and it leaves member details out. Documented in the
operations page and in AGENTS.md next to the other commands.

## PR 12

**Refuse a second hold on the same book**

Double clicking the hold button put a member in the queue twice, so they were
offered two copies. Placing a hold is now refused if the member already has one that
is waiting or ready to pick up.
