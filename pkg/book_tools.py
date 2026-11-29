import json
import sqlite3


def connect_db(db_name: str = "books.db") -> sqlite3.Connection:
    """Connect to an SQLite database and configure row access by column name.

    Args:
        db_name: Path or filename of the SQLite database. Defaults to
            "books.db".

    Returns:
        sqlite3.Connection: Open database connection with row_factory set to
        sqlite3.Row.
    """
    # Open a connection to the SQLite database file (defaults to books.db)
    conn = sqlite3.connect(db_name)
    # Use sqlite3.Row so query rows can be accessed by column name
    conn.row_factory = sqlite3.Row
    # Return the database connection object
    return conn


def create_books_table(conn: sqlite3.Connection) -> None:
    """Create the books table and its constraints if it does not exist.

    Args:
        conn: Active SQLite database connection.

    Returns:
        None
    """
    # Create a cursor object to execute SQL statements
    cursor = conn.cursor()
    # Create the books table if it does not already exist; seq auto-increments,
    # id is non-null and unique, and borrowed defaults to 0 (available)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            price INTEGER NOT NULL CHECK (price > 0),
            borrowed INTEGER NOT NULL DEFAULT 0 CHECK (borrowed IN (0, 1))
        );
        """
    )


def count_books(conn: sqlite3.Connection) -> int:
    """Return the total number of rows currently stored in the books table.

    Args:
        conn: Active SQLite database connection.

    Returns:
        int: Total book count, or 0 if no rows are found.
    """
    # Create a cursor and query the total number of rows in the books table
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM books")
    # Fetch the single result row
    row = cursor.fetchone()
    # Return the count if a row exists, otherwise return 0
    return row[0] if row is not None else 0


def import_books_from_json(conn: sqlite3.Connection, file_name: str) -> int:
    """Import initial book records from a JSON file into the books table.

    Args:
        conn: Active SQLite database connection.
        file_name: Path to the source JSON file containing book records.

    Returns:
        int: Number of imported records when successful; otherwise None on
        SQLite error.
    """
    # Load initial book records from the JSON file
    books_data = read_books(file_name)
    # Prepare a list of tuples to insert in order
    records = []

    # Convert each book entry from JSON types to database values
    for book in books_data:
        # Convert JSON boolean (true/false) to SQLite integer (1/0)
        borrowed_value = 1 if book["borrowed"] else 0
        records.append(
            (
                book["id"],
                book["title"],
                book["author"],
                book["price"],
                borrowed_value,
            )
        )

    cursor = conn.cursor()
    try:
        # Batch-insert all records using parameterized placeholders (?)
        cursor.executemany(
            """
            INSERT INTO books (id, title, author, price, borrowed)
            VALUES (?, ?, ?, ?, ?)
            """,
            records,
        )
        # Commit the transaction only after all inserts succeed
        conn.commit()
        # Return the number of imported records
        return len(records)
    except sqlite3.Error as e:
        # Roll back uncommitted changes if the database insert fails
        conn.rollback()
        print(f"匯入失敗：{e}")


def borrowed_status(
    conn: sqlite3.Connection, book_id: str
) -> tuple[str, int] | None:
    """Toggle a book's borrowed status (0 <-> 1) by book ID and commit.

    Args:
        conn: Active SQLite database connection.
        book_id: Exact book ID string to look up and update.

    Returns:
        tuple[str, int] | None: A (title, new_status) tuple if updated, or
        None if the book ID is not found or a database error occurs.
    """
    cursor = conn.cursor()
    try:
        # Look up the title and current borrowed status by exact book ID
        # (keep the trailing comma for a single-element tuple)
        cursor.execute(
            "SELECT title, borrowed FROM books WHERE id = ?", (book_id,)
        )
        row = cursor.fetchone()
        # Return None if no matching book is found
        if row is None:
            return None

        # Extract the title and toggle borrowed status between 0 and 1
        title = row["title"]
        new_status = 1 if row["borrowed"] == 0 else 0

        # Update the book's borrowed status using a parameterized query
        cursor.execute(
            "UPDATE books SET borrowed = ? WHERE id = ?",
            (new_status, book_id),
        )
        # Commit the change to books.db
        conn.commit()
        # Return the book title and updated status
        return title, new_status
    except sqlite3.Error:
        # Roll back on database error
        conn.rollback()


def read_books(file_name: str) -> list[dict[str, object]]:
    """Read and parse book records from a UTF-8 encoded JSON file.

    Args:
        file_name: Path to the JSON file to read.

    Returns:
        list[dict[str, object]]: List of book dictionaries loaded from JSON.
    """
    # Open the JSON file using UTF-8 encoding and parse its contents
    with open(file_name, "r", encoding="utf-8") as file:
        books = json.load(file)
        return books


def write_books(conn: sqlite3.Connection, file_name: str) -> int:
    """Export all books ordered by seq ascending to a UTF-8 JSON file.

    Args:
        conn: Active SQLite database connection.
        file_name: Destination path for the exported JSON file.

    Returns:
        int: Number of exported book records.
    """
    cursor = conn.cursor()
    # Query all books ordered by seq ascending (excluding seq from export)
    cursor.execute(
        """
        SELECT id, title, author, price, borrowed
        FROM books
        ORDER BY seq ASC
        """
    )
    rows = cursor.fetchall()

    # Convert each row into a dictionary with borrowed mapped to a boolean
    export_books = []
    for row in rows:
        export_books.append(
            {
                "id": row["id"],
                "title": row["title"],
                "author": row["author"],
                "price": row["price"],
                "borrowed": bool(row["borrowed"]),
            }
        )

    with open(file_name, "w", encoding="utf-8") as file:
        json.dump(export_books, file, ensure_ascii=False, indent=4)

    # Return the number of exported books
    return len(export_books)


def show_books(conn: sqlite3.Connection) -> None:
    """Display all books ordered by seq ascending in a formatted table.

    Args:
        conn: Active SQLite database connection.

    Returns:
        None
    """
    cursor = conn.cursor()
    # Query all books ordered by insertion sequence (seq)
    cursor.execute(
        """
        SELECT id, title, author, price, borrowed
        FROM books
        ORDER BY seq ASC
        """
    )
    rows = cursor.fetchall()

    # Display a message and exit early if the table is empty
    if not rows:
        print("目前沒有書籍資料")
        return

    # Print table header
    print(f"{'編號':<4}  {'書籍編號':<8}  {'書名':<16}  {'作者':<10}  {'價格':>8}  {'狀態'}")
    # Number rows starting at 1 with enumerate()
    for index, book in enumerate(rows, start=1):
        status = "已借出" if book["borrowed"] == 1 else "可借閱"
        print(
            f"{index:>4}  {book['id']:<8}  {book['title']:<16}  "
            f"{book['author']:<10}  {book['price']:>8,}  {status}"
        )


def search_books(conn: sqlite3.Connection, keyword: str) -> list[sqlite3.Row]:
    """Search books whose title matches a keyword using parameterized LIKE.

    Args:
        conn: Active SQLite database connection.
        keyword: Search keyword matched against book titles.

    Returns:
        list[sqlite3.Row]: Matching book rows ordered by seq ascending.
    """
    cursor = conn.cursor()
    # Search titles using a parameterized LIKE pattern and sort by seq ASC
    cursor.execute(
        """
        SELECT id, title, author, price, borrowed
        FROM books
        WHERE title LIKE ?
        ORDER BY seq ASC
        """,
        (f"%{keyword.strip()}%",),
    )
    return cursor.fetchall()


def show_last_three_and_stats(conn: sqlite3.Connection) -> None:
    """Display up to the last 3 added books and summary statistics.

    Args:
        conn: Active SQLite database connection.

    Returns:
        None
    """
    cursor = conn.cursor()
    # Query total book count first
    cursor.execute("SELECT COUNT(*) FROM books")
    total_row = cursor.fetchone()
    total_count = total_row[0] if total_row is not None else 0

    # If there are no books, show message without average price and return
    if total_count == 0:
        print("目前沒有書籍資料")
        return

    # Fetch up to the 3 most recently added books, then reverse to oldest-to-newest order
    cursor.execute(
        """
        SELECT id, title, author, price, borrowed
        FROM books
        ORDER BY seq DESC
        LIMIT 3
        """
    )
    recent_rows = cursor.fetchall()
    recent_rows.reverse()

    # Print the last 3 books table
    print("--- 最後 3 筆書籍 ---")
    print(f"{'編號':<4}  {'書籍編號':<8}  {'書名':<16}  {'作者':<10}  {'價格':>8}  {'狀態'}")
    for index, book in enumerate(recent_rows, start=1):
        status = "已借出" if book["borrowed"] == 1 else "可借閱"
        print(
            f"{index:>4}  {book['id']:<8}  {book['title']:<16}  "
            f"{book['author']:<10}  {book['price']:>8,}  {status}"
        )

    # Count available books (borrowed = 0) and borrowed books (borrowed = 1)
    cursor.execute("SELECT COUNT(*) FROM books WHERE borrowed = 0")
    available_row = cursor.fetchone()
    available_count = available_row[0] if available_row is not None else 0

    cursor.execute("SELECT COUNT(*) FROM books WHERE borrowed = 1")
    borrowed_row = cursor.fetchone()
    borrowed_count = borrowed_row[0] if borrowed_row is not None else 0

    # Compute total price and average price across all books
    cursor.execute("SELECT SUM(price), AVG(price) FROM books")
    price_row = cursor.fetchone()
    total_price = price_row[0] if price_row and price_row[0] is not None else 0
    avg_price = price_row[1] if price_row is not None else None

    print("\n--- 書籍統計 ---")
    print(f"書籍總數：{total_count}")
    print(f"可借閱：{available_count}")
    print(f"已借出：{borrowed_count}")
    print(f"價格合計：{total_price:,} 元")
    if avg_price is not None:
        print(f"平均價格：{avg_price:.2f} 元")
