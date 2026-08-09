from database import get_connection

connection = get_connection()

if connection:
    print("✅ MySQL Connected Successfully!")

    cursor = connection.cursor()

    cursor.execute("SHOW TABLES")

    tables = cursor.fetchall()

    print("\nTables in manufacturing_db:")

    for table in tables:
        print(table[0])

    cursor.close()
    connection.close()

else:
    print("❌ MySQL Connection Failed!")
