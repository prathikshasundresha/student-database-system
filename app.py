import streamlit as st
import sqlite3
import urllib.parse
import pandas as pd

st.set_page_config(page_title="Student Database", page_icon="🎓", layout="wide")

# Database Setup
conn = sqlite3.connect("final_marksheet.db", check_same_thread=False)
cursor = conn.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS marksheet (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no TEXT,
        name TEXT,
        subject TEXT,
        score REAL,
        phone TEXT
    )
""")
conn.commit()

def format_phone(phone_str):
    clean = "".join(filter(str.isdigit, str(phone_str)))
    if len(clean) == 10:
        return "91" + clean
    return clean

st.sidebar.title("🎮 App Control Panel")
menu = ["🔍 Public Search Engine", "📝 Faculty: Log Performance", "📢 Faculty: Communication Center", "🗂️ Faculty: Master Database"]
choice = st.sidebar.selectbox("Navigation Options", menu)

is_authenticated = False
if choice in ["📝 Faculty: Log Performance", "📢 Faculty: Communication Center", "🗂️ Faculty: Master Database"]:
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔒 Faculty Authentication")
    password_input = st.sidebar.text_input("Enter Faculty Pin Code", type="password")
    if password_input == "faculty123":  
        is_authenticated = True
        st.sidebar.success("Access Granted!")
    elif password_input != "":
        st.sidebar.error("Incorrect Pin Code!")

if choice == "🔍 Public Search Engine":
    st.title("🎓 Student Scorecard Portal")
    search_roll = st.text_input("University Roll Number", placeholder="e.g., 123CSE24").strip()
    
    if search_roll:
        cursor.execute("SELECT name, subject, score, phone FROM marksheet WHERE roll_no = ?", (search_roll,))
        records = cursor.fetchall()
        
        if records:
            student_name = records[0][0]
            st.markdown(f"## 📋 Student Profile: **{student_name}**")
            total_marks = 0
            subject_count = len(records)
            subject_names = []
            subject_scores = []
            
            cols = st.columns(min(subject_count, 4))
            for idx, item in enumerate(records):
                s_name, s_score = item[1], item[2]
                total_marks += s_score
                subject_names.append(s_name)
                subject_scores.append(s_score)
                
                current_col = cols[idx % len(cols)]
                if s_score < 35:
                    current_col.metric(label=f"🔴 {s_name}", value=f"{s_score}/100", delta="FAIL", delta_color="inverse")
                elif s_score < 45:
                    current_col.metric(label=f"🟡 {s_name}", value=f"{s_score}/100", delta="Warning", delta_color="off")
                else:
                    current_col.metric(label=f"✅ {s_name}", value=f"{s_score}/100", delta="PASS")
            
            avg_percentage = total_marks / subject_count
            calculated_cgpa = round(avg_percentage / 9.5, 2)
            if calculated_cgpa > 10.0: calculated_cgpa = 10.0
            
            st.markdown("---")
            st.subheader(f"📊 Overall CGPA Assessment: **{calculated_cgpa} / 10.0**")
            chart_data = pd.DataFrame({"Subjects": subject_names, "Scores / 100": subject_scores})
            st.bar_chart(chart_data.set_index("Subjects"))
        else:
            st.error("No official records found matching that Roll Number profile.")

elif choice == "📝 Faculty: Log Performance":
    st.title("📝 Performance Entry Dashboard")
    if not is_authenticated:
        st.info("🔒 Please enter the correct Faculty Pin Code in the sidebar to log marks.")
    else:
        with st.form("faculty_log_form", clear_on_submit=True):
            roll = st.text_input("University Roll Number").strip()
            student_name = st.text_input("Student Full Name").strip()
            subject_name = st.text_input("Subject Name").strip()
            score = st.number_input("Obtained Score (Out of 100)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
            phone = st.text_input("WhatsApp Number (e.g., 9876543210)").strip()
            submit = st.form_submit_button("Lock Performance Metric")
            
            if submit:
                if roll and student_name and subject_name and phone:
                    cursor.execute("INSERT INTO marksheet (roll_no, name, subject, score, phone) VALUES (?, ?, ?, ?, ?)", (roll, student_name, subject_name, score, phone))
                    conn.commit()
                    st.success(f"Successfully recorded data freshly!")
                else:
                    st.error("All fields are required.")

elif choice == "📢 Faculty: Communication Center":
    st.title("📢 Instant Communication Center")
    if not is_authenticated:
        st.info("🔒 Please enter the correct Faculty Pin Code in the sidebar to send text triggers.")
    else:
        cursor.execute("SELECT roll_no, name, subject, score, phone FROM marksheet")
        all_entries = cursor.fetchall()
        found_alerts = False
        
        for entry in all_entries:
            roll, name, subject, score, phone = entry
            cleaned_phone = format_phone(phone)
            
            if score < 35:
                found_alerts = True
                st.error(f"🔴 **CRITICAL FAIL**: {name} ({roll}) scored **{score}** in **{subject}**.")
                fail_text = f"🚨 OFFICIAL NOTICE: Hello {name}, you have scored {score}/100 in {subject}, which is below the minimum passing requirement of 35."
                encoded_fail = urllib.parse.quote(fail_text)
                
                # USE WEB LINK INSTEAD OF APP REDIRECTION TO BYPASS WINDOWS BLOCKS
                final_link = f"https://whatsapp.com{cleaned_phone}&text={encoded_fail}"
                st.link_button(f"📲 Send WhatsApp Fail Alert to {name}", final_link)
                st.markdown("---")
            elif score < 45:
                found_alerts = True
                st.warning(f"🟡 **WARNING GRADE**: {name} ({roll}) scored **{score}** in **{subject}**.")
                warn_text = f"⚠️ ACADEMIC ALERT: Hello {name}, your score in {subject} is {score}/100. This is a passing grade, but below the target threshold of 45."
                encoded_warn = urllib.parse.quote(warn_text)
                
                # USE WEB LINK INSTEAD OF APP REDIRECTION TO BYPASS WINDOWS BLOCKS
                final_link = f"https://whatsapp.com{cleaned_phone}&text={encoded_warn}"
                st.link_button(f"💬 Send Improvement Prompt to {name}", final_link)
                st.markdown("---")
                
        if not found_alerts:
            st.success("🎉 Academic Health Check Clear.")

elif choice == "🗂️ Faculty: Master Database":
    st.title("🗂️ Master Administrative Log Records")
    if not is_authenticated:
        st.info("🔒 Please enter the correct Faculty Pin Code.)")
    else:
        df = pd.read_sql_query("SELECT id AS 'Entry ID', roll_no AS 'Roll Number', name AS 'Student Name', subject AS 'Subject', score AS 'Score / 100', phone AS 'Contact Log' FROM marksheet", conn)
        if not df.empty:
            st.dataframe(df, use_container_width=True)
            csv_buffer = df.to_csv(index=False).encode('utf-8')
            st.download_button(label="📥 Download Excel File", data=csv_buffer, file_name="Master_Records.csv", mime="text/csv")
            
            st.markdown("---")
            delete_id = st.number_input("Enter Entry ID to Delete", min_value=1, step=1)
            if st.button("Delete Record", type="primary"):
                cursor.execute("DELETE FROM marksheet WHERE id = ?", (delete_id,))
                conn.commit()
                st.success("Scrubbed.")
                st.rerun()
        else:
            st.info("The database registry contains zero entries at this point.")