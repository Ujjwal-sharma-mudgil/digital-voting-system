"""
DIGITAL VOTING SYSTEM
==========================================================
Class XII Computer Science Project (CBSE, Subject Code 083)

A console-based voting system for a school election.

Syllabus topics used:
    - Functions (default parameters, return values)
    - Exception handling (try-except-finally)
    - Python-MySQL connectivity (connect, cursor, execute, commit,
      fetchone, fetchall, rowcount, %s in queries)
    - SQL: CREATE/USE DATABASE, CREATE TABLE, PRIMARY KEY, FOREIGN KEY,
      UNIQUE, NOT NULL, INSERT, SELECT, UPDATE, DELETE, WHERE, ORDER BY,
      GROUP BY, COUNT(), MAX()
    - Data structure: STACK (push / pop using a list)
    - Text/CSV files: csv.reader, csv.writer, writerow, writerows
    - Dictionary, lists, tuples, loops, strings

Why a stack?
    "Undo last vote" must always remove the MOST RECENT vote.
    A stack is Last-In-First-Out, so pop() always gives the last
    vote that was cast. The stack lives in memory, so undo works
    only for votes cast in the current run of the program.

Roles:
    VOTER  - can only cast a vote.
    ADMIN  - (password protected) manages candidates/voters, undoes
             votes, sees results, imports/exports CSV files.

Before running:
    1. Start the MySQL server.
    2. pip install mysql-connector-python
    3. Put your MySQL password in DB_PASSWORD below.
    4. Run this file. The database and tables are created
       automatically the first time.
==========================================================
"""

import mysql.connector
from mysql.connector import Error
import csv

# ----------------------------------------------------------
# SETTINGS - change these as needed
# ----------------------------------------------------------
DB_PASSWORD = "1234"            # <-- your MySQL root password
ADMIN_PASSWORD = "admin123"  # <-- password for the admin menu
BAR_CHAR = "█"            # <-- character used to draw the bar chart (use "#" if it shows as ?)

# The STACK: a plain list. Each item is a tuple (voter_id, voter_name)
vote_stack = []


# ==========================================================
# STACK OPERATIONS
# ==========================================================

def push(stack, item):
    """PUSH: add an item on top of the stack."""
    stack.append(item)


def pop(stack):
    """POP: remove and return the top item of the stack."""
    return stack.pop()


def is_empty(stack):
    """Returns True if the stack has no items."""
    return len(stack) == 0


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def get_connection(use_db=True):
    """Connects to MySQL. If use_db is False, connects without
    selecting a database (needed before the database exists)."""
    if use_db:
        return mysql.connector.connect(host="localhost", user="root",
                                       password=DB_PASSWORD,
                                       database="voting_db")
    else:
        return mysql.connector.connect(host="localhost", user="root",
                                       password=DB_PASSWORD)


def get_text(prompt, max_len=50):
    """Keeps asking until the user types a non-empty text that is
    not longer than max_len characters (default 50)."""
    while True:
        text = input(prompt).strip()
        if text == "":
            print("This field cannot be empty.")
        elif len(text) > max_len:
            print("Too long. Maximum", max_len, "characters allowed.")
        else:
            return text


def get_number(prompt):
    """Keeps asking until the user types a valid whole number."""
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Please enter a valid number.")


def next_candidate_id(cursor):
    """Returns the next free candidate ID (MAX + 1).
    If the table is empty, MAX() gives NULL (None in Python)."""
    cursor.execute("SELECT MAX(candidate_id) FROM candidates")
    row = cursor.fetchone()
    if row[0] is None:
        return 1
    return row[0] + 1


# ==========================================================
# DATABASE SETUP
# ==========================================================

def setup_database():
    """Creates the database and tables only if they do not exist yet.
    Uses SHOW DATABASES / SHOW TABLES to check. Returns True if the
    database is ready, False if something went wrong."""
    conn = None
    try:
        conn = get_connection(False)
        cursor = conn.cursor()

        cursor.execute("SHOW DATABASES")
        if ("voting_db",) not in cursor.fetchall():
            cursor.execute("CREATE DATABASE voting_db")
        cursor.execute("USE voting_db")

        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()

        if ("candidates",) not in tables:
            cursor.execute("""CREATE TABLE candidates (
                                candidate_id INT PRIMARY KEY,
                                name VARCHAR(50) NOT NULL,
                                symbol VARCHAR(50) NOT NULL UNIQUE)""")

        if ("voters",) not in tables:
            cursor.execute("""CREATE TABLE voters (
                                voter_id VARCHAR(20) PRIMARY KEY,
                                name VARCHAR(50) NOT NULL,
                                has_voted INT NOT NULL)""")

        # voter_id as PRIMARY KEY = one vote per voter, enforced by MySQL.
        # FOREIGN KEY links this table to the other two: a vote can only
        # refer to a voter that exists in voters and a candidate that
        # exists in candidates. MySQL itself rejects anything else.
        if ("votes",) not in tables:
            cursor.execute("""CREATE TABLE votes (
                                voter_id VARCHAR(20) PRIMARY KEY,
                                candidate_id INT NOT NULL,
                                FOREIGN KEY (voter_id)
                                    REFERENCES voters(voter_id),
                                FOREIGN KEY (candidate_id)
                                    REFERENCES candidates(candidate_id))""")

        conn.commit()
        print("Database ready.")
        return True

    except Error as e:
        print("Could not set up the database:", e)
        return False
    finally:
        if conn is not None:
            conn.close()


# ==========================================================
# CANDIDATE FUNCTIONS
# ==========================================================

def add_candidate():
    """Adds one candidate. The ID is generated automatically."""
    name = get_text("Enter candidate's name: ")
    symbol = get_text("Enter election symbol: ")

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        new_id = next_candidate_id(cursor)
        cursor.execute("INSERT INTO candidates VALUES (%s, %s, %s)",
                       (new_id, name, symbol))
        conn.commit()
        print("Candidate added with ID", new_id)
    except Error as e:
        print("Could not add candidate (symbol may already be taken).")
        print("Details:", e)
    finally:
        if conn is not None:
            conn.close()


def view_candidates():
    """Shows all candidates. Returns how many candidates there are."""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT candidate_id, name, symbol FROM candidates "
                       "ORDER BY candidate_id")
        rows = cursor.fetchall()

        if len(rows) == 0:
            print("No candidates found.")
        else:
            print("\nID | Name | Symbol")
            print("-" * 30)
            for row in rows:
                print(row[0], "|", row[1], "|", row[2])
        return len(rows)
    except Error as e:
        print("Database error:", e)
        return 0
    finally:
        if conn is not None:
            conn.close()


# ==========================================================
# VOTER FUNCTIONS
# ==========================================================

def register_voter():
    """Registers one voter. voter_id is the PRIMARY KEY, so a
    duplicate ID is rejected by MySQL."""
    voter_id = get_text("Enter voter ID (e.g. roll number): ", 20)
    name = get_text("Enter voter's name: ")

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO voters VALUES (%s, %s, 0)",
                       (voter_id, name))
        conn.commit()
        print("Voter registered successfully.")
    except Error as e:
        print("Could not register voter (ID may already exist).")
        print("Details:", e)
    finally:
        if conn is not None:
            conn.close()


def view_voters():
    """Shows all voters and whether each has voted."""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT voter_id, name, has_voted FROM voters "
                       "ORDER BY name")
        rows = cursor.fetchall()

        if len(rows) == 0:
            print("No voters registered.")
        else:
            print("\nVoter ID | Name | Voted?")
            print("-" * 30)
            for row in rows:
                if row[2] == 1:
                    status = "Yes"
                else:
                    status = "No"
                print(row[0], "|", row[1], "|", status)
    except Error as e:
        print("Database error:", e)
    finally:
        if conn is not None:
            conn.close()


# ==========================================================
# CSV IMPORT (reading a CSV file with csv.reader)
# ==========================================================

def import_candidates_csv():
    """Reads candidates from a CSV file (columns: name, symbol)
    and inserts each row into the candidates table."""
    filename = get_text("Enter CSV file name (e.g. candidates.csv): ")
    added = 0
    skipped = 0

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        with open(filename, "r") as f:
            reader = csv.reader(f)
            for row in reader:
                # skip blank lines and the header row (if any)
                if len(row) < 2 or row[0].strip().lower() == "name":
                    continue
                try:
                    new_id = next_candidate_id(cursor)
                    cursor.execute("INSERT INTO candidates VALUES (%s, %s, %s)",
                                   (new_id, row[0].strip(), row[1].strip()))
                    added = added + 1
                except Error:
                    skipped = skipped + 1   # e.g. symbol already exists

        conn.commit()
        print("Imported:", added, "| Skipped (duplicates/errors):", skipped)

    except FileNotFoundError:
        print("File not found. Keep the CSV file in the same folder as this program.")
    except Error as e:
        print("Database error:", e)
    finally:
        if conn is not None:
            conn.close()


def import_voters_csv():
    """Reads voters from a CSV file (columns: voter_id, name)
    and inserts each row into the voters table."""
    filename = get_text("Enter CSV file name (e.g. voters.csv): ")
    added = 0
    skipped = 0

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        with open(filename, "r") as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) < 2 or row[0].strip().lower() == "voter_id":
                    continue
                try:
                    cursor.execute("INSERT INTO voters VALUES (%s, %s, 0)",
                                   (row[0].strip(), row[1].strip()))
                    added = added + 1
                except Error:
                    skipped = skipped + 1   # e.g. voter ID already exists

        conn.commit()
        print("Imported:", added, "| Skipped (duplicates/errors):", skipped)

    except FileNotFoundError:
        print("File not found. Keep the CSV file in the same folder as this program.")
    except Error as e:
        print("Database error:", e)
    finally:
        if conn is not None:
            conn.close()


# ==========================================================
# VOTING (STACK USED HERE)
# ==========================================================

def cast_vote():
    """A voter enters their ID and votes for one candidate.
    On success the vote is PUSHED onto the stack."""
    voter_id = get_text("Enter your voter ID: ", 20)

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # 1. Is this voter registered?
        cursor.execute("SELECT name, has_voted FROM voters WHERE voter_id = %s",
                       (voter_id,))
        voter = cursor.fetchone()
        if voter is None:
            print("Voter ID not found. Please ask the admin to register you.")
            return

        voter_name = voter[0]

        # 2. Has this voter already voted?
        if voter[1] == 1:
            print(voter_name, "has already voted. Duplicate voting is not allowed.")
            return

        # 3. Show candidates and take the choice
        print("Welcome,", voter_name)
        if view_candidates() == 0:
            return
        candidate_id = get_number("Enter candidate ID to vote for: ")

        cursor.execute("SELECT name FROM candidates WHERE candidate_id = %s",
                       (candidate_id,))
        candidate = cursor.fetchone()
        if candidate is None:
            print("Invalid candidate ID. Vote not cast.")
            return

        # 4. Confirm before saving
        sure = input("Confirm vote for " + candidate[0] + "? (y/n): ").strip().lower()
        if sure != "y":
            print("Vote cancelled.")
            return

        # 5. Save the vote and mark the voter as 'voted'
        cursor.execute("INSERT INTO votes VALUES (%s, %s)",
                       (voter_id, candidate_id))
        cursor.execute("UPDATE voters SET has_voted = 1 WHERE voter_id = %s",
                       (voter_id,))
        conn.commit()

        # 6. PUSH onto the stack (this makes undo possible)
        push(vote_stack, (voter_id, voter_name))
        print("Your vote has been recorded. Thank you!")

    except Error as e:
        print("Database error:", e)
    finally:
        # runs on success, on early 'return' and on errors
        if conn is not None:
            conn.close()


def undo_last_vote():
    """ADMIN: POPs the most recent vote from the stack and reverses it
    (deletes it from votes, sets has_voted back to 0)."""
    if is_empty(vote_stack):
        print("No votes to undo in this session.")
        return

    voter_id, voter_name = pop(vote_stack)      # POP

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM votes WHERE voter_id = %s", (voter_id,))
        deleted = cursor.rowcount               # how many rows were deleted
        cursor.execute("UPDATE voters SET has_voted = 0 WHERE voter_id = %s",
                       (voter_id,))
        conn.commit()
        print("Undone: the vote of " + voter_name + " was removed (rows deleted: "
              + str(deleted) + "). They may vote again.")
    except Error as e:
        print("Database error while undoing:", e)
        push(vote_stack, (voter_id, voter_name))   # undo failed, put it back
    finally:
        if conn is not None:
            conn.close()


def view_vote_history():
    """ADMIN: shows who voted in this session, latest first, by reading the
    stack from top to bottom WITHOUT popping. Only names are shown, never
    the candidate chosen (secret ballot)."""
    if is_empty(vote_stack):
        print("No votes cast yet in this session.")
        return

    print("\nVoters in this session (latest first):")
    for i in range(len(vote_stack) - 1, -1, -1):
        print(vote_stack[i][0], "-", vote_stack[i][1])


# ==========================================================
# RESULTS
# ==========================================================

def get_tally():
    """Returns a list of [votes, name, symbol] sorted by votes (highest
    first). Candidates with zero votes are included.

    Step 1: GROUP BY counts votes per candidate -> stored in a dictionary.
    Step 2: every candidate is looked up in the dictionary; if absent,
            .get() returns 0."""
    tally = []
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT candidate_id, COUNT(*) FROM votes "
                       "GROUP BY candidate_id")
        counts = {}
        for row in cursor.fetchall():
            counts[row[0]] = row[1]

        cursor.execute("SELECT candidate_id, name, symbol FROM candidates")
        for row in cursor.fetchall():
            votes = counts.get(row[0], 0)
            tally.append([votes, row[1], row[2]])

        tally.sort(reverse=True)
    except Error as e:
        print("Database error:", e)
    finally:
        if conn is not None:
            conn.close()
    return tally


def show_bar_chart(tally):
    """Prints a text bar chart: one block character per vote.
    Long bars are scaled so the longest bar is at most 30 characters.
    tally is already sorted, so tally[0][0] is the highest vote count."""
    top = tally[0][0]

    # find the longest candidate name, so that all the bars line up
    width = 0
    for t in tally:
        if len(t[1]) > width:
            width = len(t[1])

    print("\nVOTE CHART")
    for t in tally:
        votes = t[0]
        if top > 30:
            length = votes * 30 // top        # scale down long bars
            if length == 0 and votes > 0:
                length = 1                    # a candidate with votes always shows a bar
        else:
            length = votes
        name = t[1] + " " * (width - len(t[1]))   # pad the name with spaces
        print(name + " : " + BAR_CHAR * length + " (" + str(votes) + " vote(s))")


def view_tally():
    """ADMIN: shows votes for each candidate, the total votes and a bar chart."""
    tally = get_tally()
    if len(tally) == 0:
        print("No candidates found.")
        return

    print("\nTALLY")
    print("Candidate | Symbol | Votes")
    print("-" * 30)
    total = 0
    for t in tally:
        print(t[1], "|", t[2], "|", t[0])
        total = total + t[0]
    print("Total votes cast:", total)
    show_bar_chart(tally)


def declare_winner():
    """ADMIN: announces the winner (or a tie)."""
    tally = get_tally()
    if len(tally) == 0:
        print("No candidates found.")
        return
    if tally[0][0] == 0:
        print("No votes have been cast yet.")
        return

    top = tally[0][0]
    winners = []
    for t in tally:
        if t[0] == top:
            winners.append(t)

    if len(winners) > 1:
        print("\nIt is a TIE between:")
        for w in winners:
            print("  " + w[1] + " (" + w[2] + ") - " + str(w[0]) + " vote(s)")
    else:
        print("\nWINNER: " + winners[0][1] + " (" + winners[0][2] + ") with "
              + str(winners[0][0]) + " vote(s)!")


# ==========================================================
# CSV EXPORT (writing a CSV file with csv.writer)
# ==========================================================

def export_results_csv():
    """ADMIN: saves the final tally to results.csv."""
    tally = get_tally()
    if len(tally) == 0:
        print("Nothing to export.")
        return

    rows = []
    for t in tally:
        rows.append([t[1], t[2], t[0]])      # Candidate, Symbol, Votes

    try:
        with open("results.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Candidate", "Symbol", "Votes"])   # header
            writer.writerows(rows)                              # all rows
        print("Results saved to results.csv")
    except Exception as e:
        print("Could not write the file:", e)


# ==========================================================
# ADMIN LOGIN AND MENUS
# ==========================================================

def admin_login():
    """Allows 3 attempts. Returns True if the password is correct."""
    attempts = 0
    while attempts < 3:
        password = input("Enter admin password: ")
        if password == ADMIN_PASSWORD:
            return True
        attempts = attempts + 1
        print("Wrong password.", 3 - attempts, "attempt(s) left.")
    return False


def admin_menu():
    """Menu shown only after a successful admin login."""
    while True:
        print("""
------------- ADMIN MENU -------------
1.  Add Candidate
2.  View Candidates
3.  Register Voter
4.  View Voters
5.  Import Candidates from CSV
6.  Import Voters from CSV
7.  Undo Last Vote
8.  View Voters of This Session
9.  View Tally
10. Declare Winner
11. Export Results to CSV
12. Logout
--------------------------------------""")
        choice = input("Enter your choice (1-12): ").strip()

        if choice == "1":
            add_candidate()
        elif choice == "2":
            view_candidates()
        elif choice == "3":
            register_voter()
        elif choice == "4":
            view_voters()
        elif choice == "5":
            import_candidates_csv()
        elif choice == "6":
            import_voters_csv()
        elif choice == "7":
            undo_last_vote()
        elif choice == "8":
            view_vote_history()
        elif choice == "9":
            view_tally()
        elif choice == "10":
            declare_winner()
        elif choice == "11":
            export_results_csv()
        elif choice == "12":
            print("Logged out.")
            break
        else:
            print("Invalid choice. Please try again.")


def main():
    """Main menu: voter or admin."""
    print("=" * 40)
    print("       DIGITAL VOTING SYSTEM")
    print("=" * 40)

    if not setup_database():
        print("Exiting. Check that MySQL is running and DB_PASSWORD is correct.")
        return

    while True:
        print("""
------------- MAIN MENU -------------
1. Cast Vote (Voter)
2. Admin Login
3. Exit
-------------------------------------""")
        choice = input("Enter your choice (1-3): ").strip()

        if choice == "1":
            cast_vote()
        elif choice == "2":
            if admin_login():
                admin_menu()
            else:
                print("Too many wrong attempts. Returning to main menu.")
        elif choice == "3":
            print("Thank you for using the Digital Voting System. Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")


main()
