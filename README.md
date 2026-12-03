# Digital Voting System

A console-based digital e-voting system built with **Python** and **MySQL**. Designed to simulate a secure and streamlined election workflow with real-time database tracking.

## Features

* **User Authentication:** Verifies voter eligibility and prevents duplicate voting.
* **Candidate Selection:** Displays active candidates and records voter choices cleanly.
* **Secure Ballot Processing:** Directly logs and validates ballots in a relational MySQL database.
* **Real-Time Result Aggregation:** Dynamically tallies votes and displays live election standings.

## Tech Stack

* **Language:** Python 3.x
* **Database:** MySQL
* **Connector:** `mysql-connector-python`

## Getting Started

### Prerequisites
Make sure you have Python and MySQL Server installed on your machine, along with the MySQL connector library:Installation & Setup
Clone the repository:

Bash
git clone [https://github.com/Ujjwal-sharma-mudgil/digital-voting-system.git](https://github.com/Ujjwal-sharma-mudgil/digital-voting-system.git)
cd digital-voting-system
Configure the Database:

Create a MySQL database (e.g., voting_db).

Set up the required tables for voters, candidates, and votes.

Update the database credentials (host, user, password, database) inside main.py.

Run the Application:

Bash
python main.py
Project Structure
Plaintext
digital-voting-system/
├── main.py          # Core application logic and database operations
└── README.md        # Project documentation

*(Note: If you end up naming your Python

## final project file
### docx
https://docs.google.com/document/d/1ESyQR71zIf1S8KhDZOgakse9tgfFv5Cn/edit?usp=sharing&ouid=110540834345414434643&rtpof=true&sd=true
### pdf
https://drive.google.com/file/d/1GDHkHwrRjoa_eO7sr7uLgb_dbZ33WIa9/view?usp=sharing


```bash
pip install mysql-connector-python 
