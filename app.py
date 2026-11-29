from pkg import book_tools
import json
import sqlite3


def main():
    conn = None
    try:
        conn = book_tools.connect_db("books.db")
        book_tools.create_books_table(conn)

        if book_tools.count_books(conn) == 0:
            imported_count = book_tools.import_books_from_json(
                conn, "books.json"
            )
            if imported_count is not None:
                print(f"已匯入 {imported_count} 筆初始書籍資料。")
    except FileNotFoundError:
        print("錯誤：找不到檔案 'books.json'，程式結束。")
        if conn is not None:
            conn.close()
        return
    except json.JSONDecodeError:
        print("錯誤：'books.json' 的 JSON 格式不正確，程式結束。")
        if conn is not None:
            conn.close()
        return
    except sqlite3.Error as e:
        print(f"資料庫啟動或匯入失敗：{e}")
        if conn is not None:
            conn.close()
        return
    except OSError as e:
        print(f"檔案讀取發生錯誤：{e}")
        if conn is not None:
            conn.close()
        return

    try:
        while True:
            print("\n--- 簡易書籍管理系統 ---")
            print("1. 顯示全部書籍")
            print("2. 新增書籍")
            print("3. 查詢書籍")
            print("4. 變更借閱狀態")
            print("5. 顯示最後 3 筆書籍與統計")
            print("6. 匯出書籍資料")
            print("7. 離開系統")
            print("-" * 24)

            choice = input("請選擇功能：").strip()

            match choice:
                case "1":
                    # 顯示全部書籍
                    print("\n--- 顯示全部書籍 ---")
                    try:
                        book_tools.show_books(conn)
                    except sqlite3.Error as e:
                        print(f"顯示書籍失敗：{e}")

                case "2":
                    # 新增書籍
                    try:
                        cursor = conn.cursor()

                        while True:
                            book_id = input("請輸入書籍編號：").strip()
                            if not book_id:
                                print("書籍編號不能為空，請重新輸入。")
                                continue
                            cursor.execute(
                                "SELECT id FROM books WHERE id = ?", (book_id,)
                                )
                            if cursor.fetchone() is not None:
                                print("書籍編號已存在，請重新輸入。")
                                continue
                            break

                        while True:
                            title = input("請輸入書名：").strip()
                            if not title:
                                print("書名不能為空，請重新輸入。")
                                continue
                            break

                        while True:
                            author = input("請輸入作者：").strip()
                            if not author:
                                print("作者不能為空，請重新輸入。")
                                continue
                            break

                        while True:
                            price_input = input("請輸入價格：").strip()
                            try:
                                price = int(price_input)
                                if price <= 0:
                                    print("價格須為大於 0 的整數，請重新輸入。")
                                    continue
                                break
                            except ValueError:
                                print("價格須為大於 0 的整數，請重新輸入。")

                        cursor.execute(
                            """
                            INSERT INTO books (
                            id, title, author, price, borrowed
                            )
                            VALUES (?, ?, ?, ?, ?)
                            """,
                            (book_id, title, author, price, 0),
                        )
                        conn.commit()
                        print("新增成功！")
                    except sqlite3.IntegrityError as e:
                        conn.rollback()
                        print(f"新增失敗（資料重複或違反限制）：{e}")
                    except sqlite3.Error as e:
                        conn.rollback()
                        print(f"新增失敗：{e}")

                case "3":
                    # 查詢書籍
                    while True:
                        keyword = input("請輸入書名關鍵字：").strip()
                        if not keyword:
                            print("關鍵字不能為空，請重新輸入。")
                            continue
                        break

                    try:
                        result = book_tools.search_books(conn, keyword)
                        print("\n--- 查詢結果 ---")
                        if result:
                            print(
                                f"{'編號':<4}  {'書籍編號':<8}  "
                                f"{'書名':<16}  {'作者':<10}  "
                                f"{'價格':>8}  {'狀態'}"
                            )
                            for index, book in enumerate(result, start=1):
                                status = (
                                    "已借出"
                                    if book["borrowed"] == 1
                                    else "可借閱"
                                )
                                print(
                                    f"{index:>4}  {book['id']:<8}  "
                                    f"{book['title']:<16}  "
                                    f"{book['author']:<10}  "
                                    f"{book['price']:>8,}  {status}"
                                )
                        else:
                            print("查無符合的書籍")
                    except sqlite3.Error as e:
                        print(f"查詢書籍失敗：{e}")

                case "4":
                    # 變更借閱狀態
                    book_id = input("請輸入書籍編號：").strip()
                    try:
                        result = book_tools.borrowed_status(conn, book_id)
                        if result is not None:
                            title, new_status = result
                            status = "已借出" if new_status == 1 else "可借閱"
                            print(f"「{title}」的狀態已變更為：{status}")
                        else:
                            print("查無此書籍編號")
                    except sqlite3.Error as e:
                        conn.rollback()
                        print(f"變更借閱狀態失敗：{e}")

                case "5":
                    # 顯示最後 3 筆書籍與統計
                    try:
                        book_tools.show_last_three_and_stats(conn)
                    except sqlite3.Error as e:
                        print(f"查詢最後 3 筆書籍與統計失敗：{e}")

                case "6":
                    # 匯出書籍資料
                    try:
                        exported_count = book_tools.write_books(
                            conn, "output.json"
                        )
                        print(f"已匯出 {exported_count} 筆書籍資料至 output.json。")
                    except sqlite3.Error as e:
                        print(f"資料庫查詢失敗，無法匯出：{e}")
                    except OSError as e:
                        print(f"檔案寫入發生錯誤：{e}")

                case "7":
                    # 離開系統
                    print("系統已退出。")
                    break

                case _:
                    print("輸入錯誤，請輸入 1～7 的選項。")
    finally:
        if conn is not None:
            conn.close()


# 程式啟動的開關
if __name__ == "__main__":
    main()
