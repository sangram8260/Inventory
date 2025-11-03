import streamlit as st
import mysql.connector
import bcrypt
import random
import pandas as pd
from fpdf import FPDF
import io
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# ------------------- DATABASE CONNECTION -------------------
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Sangram@8263",  # 🔴 Change to your MySQL password
        database="inventory_system"
    )

# ------------------- DATABASE INITIALIZATION -------------------
def create_tables():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS inventory_system")
    cursor.execute("USE inventory_system")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ownerdetails (
        shop_id INT AUTO_INCREMENT PRIMARY KEY,
        owner_name VARCHAR(255) NOT NULL,
        shop_name VARCHAR(255) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        password_hash VARCHAR(255) NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        product_id INT AUTO_INCREMENT PRIMARY KEY,
        shop_id INT,
        product_name VARCHAR(255),
        category VARCHAR(255),
        quantity INT,
        price DECIMAL(10,2),
        FOREIGN KEY (shop_id) REFERENCES ownerdetails(shop_id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        sale_id INT AUTO_INCREMENT PRIMARY KEY,
        shop_id INT,
        product_name VARCHAR(255),
        category VARCHAR(255),
        quantity INT,
        total_price DECIMAL(10,2),
        customer_name VARCHAR(255),
        customer_mobile VARCHAR(20),
        payment_mode VARCHAR(50),
        sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (shop_id) REFERENCES ownerdetails(shop_id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()

# ------------------- SIGNUP -------------------
def signup(owner_name, shop_name, email, password):
    conn = get_connection()
    cursor = conn.cursor()
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        cursor.execute(
            "INSERT INTO ownerdetails (owner_name, shop_name, email, password_hash) VALUES (%s, %s, %s, %s)",
            (owner_name, shop_name, email, hashed)
        )
        conn.commit()
        st.success("Signup successful! Please login.")
    except mysql.connector.IntegrityError:
        st.error("Email already exists!")
    finally:
        conn.close()

# ------------------- LOGIN -------------------
def login(email, password):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT shop_id, shop_name, password_hash FROM ownerdetails WHERE email=%s", (email,))
    result = cursor.fetchone()
    conn.close()
    if result and bcrypt.checkpw(password.encode(), result[2].encode()):
        return result[0], result[1]
    return None, None

# ------------------- EMAIL OTP CONFIG -------------------

EMAIL_ADDRESS = "sangrambehuria720@gmail.com"
EMAIL_PASSWORD = "ichdpylstvdypaub"  # Use Gmail App Password

def send_email_otp(to_email, otp):
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = to_email
        msg['Subject'] = "Your OTP for Password Reset"
        body = f"Your OTP for password reset is: {otp}\nDo not share this OTP with anyone."
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        st.error(f"❌ Email sending failed: {e}")
        return False

# ------------------- FORGOT PASSWORD UI -------------------
def forgot_password_ui():
    st.subheader("Forgot Password")

    if "otp_sent" not in st.session_state:
        st.session_state.otp_sent = False
    if "otp_store" not in st.session_state:
        st.session_state.otp_store = {}

    email = st.text_input("Enter your registered Email")

    # Send OTP
    if st.button("Send OTP") and email:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM ownerdetails WHERE email=%s", (email,))
        result = cursor.fetchone()
        conn.close()

        if not result:
            st.error("❌ This email is not registered!")
        else:
            otp = str(random.randint(1000, 9999))
            st.session_state.otp_store[email] = otp
            success = send_email_otp(email, otp)
            if success:
                st.session_state.otp_sent = True
                st.success("✅ OTP has been sent to your email!")
            else:
                st.error("❌ Failed to send OTP. Check email configuration.")

    # Reset password
    otp = st.text_input("Enter OTP")
    new_pass = st.text_input("Enter New Password", type="password")
    if st.button("Reset Password"):
        if not new_pass:
            st.error("❌ Password cannot be empty!")
        elif email in st.session_state.otp_store and st.session_state.otp_store[email] == otp:
            hashed = bcrypt.hashpw(new_pass.encode(), bcrypt.gensalt()).decode()
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE ownerdetails SET password_hash=%s WHERE email=%s", (hashed, email))
            conn.commit()
            conn.close()
            del st.session_state.otp_store[email]
            st.success("✅ Password reset successful! Please login.")
            st.session_state.otp_sent = False
        else:
            st.error("❌ Invalid OTP or Email")




# ------------------- PRODUCT MANAGEMENT -------------------
def add_product(shop_id, name, category, qty, price):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE shop_id=%s AND product_name=%s", (shop_id, name))
    if cursor.fetchone():
        st.warning("Product with this name already exists.")
        conn.close()
        return
    cursor.execute(
        "INSERT INTO products (shop_id, product_name, category, quantity, price) VALUES (%s, %s, %s, %s, %s)",
        (shop_id, name, category, qty, price)
    )
    conn.commit()
    conn.close()
    st.success("✅ Product Added Successfully!")

def update_quantity(shop_id, product_name, qty):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE products SET quantity=%s WHERE shop_id=%s AND product_name=%s", (qty, shop_id, product_name))
    conn.commit()
    conn.close()
    st.success("Quantity Updated!")

def update_price(shop_id, product_name, price):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE products SET price=%s WHERE shop_id=%s AND product_name=%s", (price, shop_id, product_name))
    conn.commit()
    conn.close()
    st.success("Price Updated!")

def delete_product(shop_id, product_name):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE shop_id=%s AND product_name=%s", (shop_id, product_name))
    conn.commit()
    conn.close()
    st.success("Product Deleted!")

# ------------------- PDF BILL -------------------
def generate_bill_pdf(bill_items, customer_name, customer_mobile, grand_total,shop_name):
    pdf = FPDF()
    pdf.add_page()
    
    pdf.set_font("Arial", "B", 18)
    pdf.cell(0, 10, shop_name, ln=True, align="C")  # Centered shop name
    pdf.ln(4)
    
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Invoice", ln=True, align="C")
    pdf.set_font("Arial", "", 12)
    pdf.ln(5)
    pdf.cell(0, 8, f"Customer Name: {customer_name}", ln=True)
    pdf.cell(0, 8, f"Mobile: {customer_mobile}", ln=True)
    pdf.ln(5)

    # Table header
    pdf.set_font("Arial", "B", 12)
    pdf.cell(60, 8, "Product", 1)
    pdf.cell(30, 8, "Unit Price", 1)
    pdf.cell(30, 8, "Quantity", 1)
    pdf.cell(30, 8, "Total", 1)
    pdf.ln()

    # Table rows
    pdf.set_font("Arial", "", 12)
    for item in bill_items:
        pdf.cell(60, 8, str(item[0]), 1)
        pdf.cell(30, 8, f"Rs {item[1]}", 1)
        pdf.cell(30, 8, str(item[2]), 1)
        pdf.cell(30, 8, f"Rs {item[3]}", 1)
        pdf.ln()

    pdf.ln(5)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, f"Grand Total: Rs {grand_total}", ln=True)

    pdf_bytes = pdf.output(dest='S').encode('latin1')
    pdf_buffer = io.BytesIO(pdf_bytes)
    pdf_buffer.seek(0)
    return pdf_buffer

# ------------------- SELL PRODUCT -------------------
def sell_products(shop_id, selected_products, product_qtys, customer_name, customer_mobile, payment_mode, sale_time):
    total_amount = 0
    bill_items = []
    conn = get_connection()
    cursor = conn.cursor()

    for product in selected_products:
        cursor.execute("SELECT product_id, quantity, price, category FROM products WHERE shop_id=%s AND product_name=%s",
                       (shop_id, product))
        result = cursor.fetchone()
        if not result:
            st.error(f"{product} not found!")
            continue
        prod_id, available_qty, unit_price, category = result
        qty_needed = product_qtys[product]

        if qty_needed > available_qty:
            st.warning(f"Only {available_qty} units available for {product}. Skipping.")
            continue

        cursor.execute("UPDATE products SET quantity=%s WHERE product_id=%s", (available_qty - qty_needed, prod_id))
        total_price = unit_price * qty_needed
        total_amount += total_price
        bill_items.append([product, unit_price, qty_needed, total_price])

        cursor.execute("""
            INSERT INTO sales (shop_id, product_name, category, quantity, total_price, customer_name, customer_mobile, payment_mode, sale_date)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (shop_id, product, category, qty_needed, total_price, customer_name, customer_mobile, payment_mode, sale_time))


    conn.commit()
    conn.close()

    if bill_items:
        st.subheader("Invoice")
        bill_df = pd.DataFrame(bill_items, columns=["Product", "Unit Price", "Quantity", "Total"])
        st.dataframe(bill_df)
        st.write(f"**Grand Total: ₹{total_amount}**")
        st.success("Sale recorded successfully!")

        pdf_file = generate_bill_pdf(bill_items, customer_name, customer_mobile, total_amount,st.session_state.shop_name)
        st.download_button("Download Bill as PDF", data=pdf_file, file_name=f"Invoice_{customer_name}.pdf", mime="application/pdf")

# ------------------- VIEW FUNCTIONS -------------------
def view_inventory(shop_id):
    conn = get_connection()
    df = pd.read_sql("SELECT product_name, category, quantity, price FROM products WHERE shop_id=%s", conn, params=(shop_id,))
    conn.close()
    return df

def view_sales(shop_id):
    conn = get_connection()
    df = pd.read_sql("SELECT product_name, category, quantity, total_price, customer_name, customer_mobile, payment_mode, sale_date FROM sales WHERE shop_id=%s", conn, params=(shop_id,))
    conn.close()
    return df

# ------------------- MAIN APP -------------------
def main():
    st.title("Inventory & Sales Management System")
    create_tables()

    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
        st.session_state.shop_id = None
        st.session_state.shop_name = None

    if not st.session_state.logged_in:
        choice = st.sidebar.radio("Choose Action", ["Login", "Signup", "Forgot Password"])

        if choice == "Signup":
            owner_name = st.text_input("Owner Name")
            shop_name = st.text_input("Shop Name")
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.button("Signup"):
                signup(owner_name, shop_name, email, password)

        elif choice == "Login":
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.button("Login"):
                shop_id, shop_name = login(email, password)
                if shop_id:
                    st.session_state.logged_in = True
                    st.session_state.shop_id = shop_id
                    st.session_state.shop_name = shop_name
                else:
                    st.error("❌ Invalid credentials!")

        elif choice == "Forgot Password":
            forgot_password_ui()

    else:
        st.sidebar.success(f"Welcome to {st.session_state.shop_name}")
        menu = st.sidebar.radio("Menu", ["Add Product", "Update Inventory", "Sell Product", "View Inventory", "View Sales History", "Get Insights", "Logout"])

        # ---------- ADD PRODUCT ----------
        if menu == "Add Product":
            name = st.text_input("Product Name", key="prod_name")
            category = st.text_input("Category", key="prod_category")
            qty = st.number_input("Quantity", min_value=1, key="prod_qty")
            price = st.number_input("Price", min_value=1.0, key="prod_price")
            if st.button("Add Product"):
                add_product(st.session_state.shop_id, name, category, qty, price)

        # ---------- UPDATE INVENTORY ----------
        elif menu == "Update Inventory":
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_name FROM products WHERE shop_id=%s", (st.session_state.shop_id,))
            products = [p[0] for p in cursor.fetchall()]
            conn.close()

            if products:
                product_name = st.selectbox("Select Product", products)
                action = st.radio("Action", ["Update Quantity", "Update Price", "Delete Product"])

                if action == "Update Quantity":
                    qty = st.number_input("Add Quantity", min_value=0)
                    if st.button("Update Quantity"):
                        conn = get_connection()
                        cursor = conn.cursor()
                        cursor.execute("SELECT quantity FROM products WHERE shop_id=%s AND product_name=%s", (st.session_state.shop_id, product_name))
                        old_qty = cursor.fetchone()[0]
                        conn.close()
                        new_qty = old_qty + qty
                        update_quantity(st.session_state.shop_id, product_name, new_qty)

                elif action == "Update Price":
                    price = st.number_input("New Price", min_value=0.0)
                    if st.button("Update Price"):
                        update_price(st.session_state.shop_id, product_name, price)

                elif action == "Delete Product":
                    if st.button("Delete Product"):
                        delete_product(st.session_state.shop_id, product_name)
            else:
                st.warning("No products to update!")

        # ---------- SELL PRODUCT ----------
        elif menu == "Sell Product":
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_name FROM products WHERE shop_id=%s AND quantity > 0", (st.session_state.shop_id,))
            products = [p[0] for p in cursor.fetchall()]
            conn.close()

            if products:
                selected_products = st.multiselect("Select Product(s)", products)
                if selected_products:
                    product_qtys = {}
                    st.subheader("Enter Quantity for Each Product")
                    for p in selected_products:
                        qty = st.number_input(f"Quantity for {p}", min_value=1, step=1)
                        product_qtys[p] = qty

                    customer_name = st.text_input("Customer Name")
                    customer_mobile = st.text_input("Customer Mobile")
                    payment_mode = st.selectbox("Payment Mode", ["Cash", "UPI", "Card", "Net Banking"])

                    if st.button("Sell & Print Bill"):
                        sale_time = datetime.now()   # ✅ Capture exact time of sale
                        sell_products(
                            st.session_state.shop_id,
                            selected_products,
                            product_qtys,
                            customer_name,
                            customer_mobile,
                            payment_mode,
                            sale_time
                        )

            else:
                st.warning("No products available!")

        # ---------- VIEW INVENTORY ----------
        elif menu == "View Inventory":
            st.subheader("Inventory")
            df = view_inventory(st.session_state.shop_id)
            if df.empty:
                st.warning("No products found.")
            else:
                categories = df["category"].dropna().unique().tolist()
                selected_cat = st.selectbox("Filter by Category", ["All"] + categories)
                if selected_cat != "All":
                    df = df[df["category"] == selected_cat]
                st.dataframe(df)

        # ---------- VIEW SALES HISTORY ----------
        elif menu == "View Sales History":
            st.subheader("Sales History")
            date_filter = st.date_input("Select Date", value=None)
            conn = get_connection()
            if date_filter:
                df = pd.read_sql("""
                    SELECT product_name, category, quantity, total_price, customer_name, customer_mobile, payment_mode, sale_date
                    FROM sales WHERE shop_id=%s AND DATE(sale_date)=%s
                """, conn, params=(st.session_state.shop_id, date_filter))
                st.write(f"Showing sales for: **{date_filter}**")
            else:
                df = view_sales(st.session_state.shop_id)
            conn.close()

            if df.empty:
                st.warning("No sales found for the selected date.")
            else:
                st.dataframe(df)


        elif menu == "Get Insights":
            st.subheader("📊 Business Insights Dashboard")
        
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT dashboard_url FROM ownerdetails WHERE shop_id=%s", (st.session_state.shop_id,))
            result = cursor.fetchone()
            conn.close()
        
            if result and result[0]:
                dashboard_url = result[0]
                st.markdown(
                    f"""
                    <iframe title="Power BI Dashboard" width="100%" height="700" 
                    src="{dashboard_url}" frameborder="0" allowFullScreen="true"></iframe>
                    """,
                    unsafe_allow_html=True
                )
            else:
                st.warning("No dashboard assigned for your shop yet. Please contact the admin.")


        # ---------- LOGOUT ----------
        elif menu == "Logout":
            st.session_state.logged_in = False
            st.session_state.shop_id = None
            st.session_state.shop_name = None
            

if __name__ == "__main__":
    main()
