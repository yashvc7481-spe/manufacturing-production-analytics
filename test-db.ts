import db from "./db";

async function testConnection() {
  try {
    const connection = await db.getConnection();

    console.log("================================");
    console.log("✅ MYSQL CONNECTED SUCCESSFULLY");
    console.log("================================");

    const [rows] = await connection.query(
      "SHOW TABLES"
    );

    console.log(rows);

    connection.release();

    process.exit(0);

  } catch (error) {

    console.log("================================");
    console.log("❌ MYSQL CONNECTION FAILED");
    console.log("================================");

    console.error(error);

    process.exit(1);
  }
}

testConnection();