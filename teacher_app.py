import streamlit as st
import pandas as pd

st.set_page_config(page_title="Student Grading Portal", layout="wide")
st.title("👩‍🏫 Teacher's Grading Portal")

def clean_num(val):
    try: return int(float(val)) if pd.notnull(val) else 0
    except: return 0

def clean_txt(val):
    return str(val).strip() if pd.notnull(val) and str(val).strip() not in ['nan', 'None', ''] else ''

st.write("### Phase 1: The Ultimate Data Extractor")
uploaded_file = st.file_uploader("Upload DepEd SF9 Excel File (.xlsx)", type=["xlsx"])

if uploaded_file is not None:
    with st.spinner("Extracting from Masterlist, Quarters, Attendance, and LOV..."):
        try:
            # ==========================================
            # --- PHASE 1: DATA EXTRACTION ---
            # ==========================================
            raw_master = pd.read_excel(uploaded_file, sheet_name="Masterlist", header=None, skiprows=2)
            final_db = raw_master.iloc[:, [1, 6, 8, 11]].copy()
            final_db.columns = ["Name", "LRN", "Sex", "Age"]
            
            final_db = final_db.dropna(subset=["Name"])
            final_db["Name"] = final_db["Name"].astype(str).str.strip()
            final_db = final_db[~final_db["Name"].isin(["MALE", "FEMALE", "Student's Name"])]

            raw_att = pd.read_excel(uploaded_file, sheet_name="Attendance", header=None, skiprows=4)
            clean_att = raw_att.iloc[:, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14]].copy()
            clean_att.columns = ["Name", "Att_Jun", "Att_Jul", "Att_Aug", "Att_Sep", "Att_Oct", "Att_Nov", "Att_Dec", "Att_Jan", "Att_Feb", "Att_Mar", "Att_Total"]
            
            clean_att = clean_att.dropna(subset=["Name"])
            clean_att["Name"] = clean_att["Name"].astype(str).str.strip()
            clean_att = clean_att[~clean_att["Name"].isin(["MALE", "FEMALE"])]
            
            final_db = pd.merge(final_db, clean_att, on="Name", how="left")

            quarters = ["Q1", "Q2", "Q3", "Q4"]
            for q in quarters:
                raw_q = pd.read_excel(uploaded_file, sheet_name=q, header=None, skiprows=8)
                clean_q = raw_q.iloc[:, [1, 5, 6, 7, 8, 9, 10, 11, 12]].copy()
                clean_q.columns = [
                    "Name", f"{q}_Filipino", f"{q}_English", f"{q}_Math", 
                    f"{q}_Science", f"{q}_AP", f"{q}_Values", f"{q}_TLE", f"{q}_MAPEH"
                ]
                clean_q = clean_q.dropna(subset=["Name"])
                clean_q["Name"] = clean_q["Name"].astype(str).str.strip()
                clean_q = clean_q[~clean_q["Name"].isin(["MALE", "FEMALE", "LEARNERS' NAMES"])]
                final_db = pd.merge(final_db, clean_q, on="Name", how="left")

            try:
                raw_lov = pd.read_excel(uploaded_file, sheet_name="LOV", header=None, skiprows=3)
                clean_lov = raw_lov.iloc[:, [1] + list(range(2, 30))].copy()
                
                lov_cols = ["Name"]
                for q in ["Q1", "Q2", "Q3", "Q4"]:
                    lov_cols.extend([f"{q}_MD1", f"{q}_MD2", f"{q}_MT1", f"{q}_MT2", f"{q}_MK", f"{q}_MB1", f"{q}_MB2"])
                clean_lov.columns = lov_cols
                
                clean_lov = clean_lov.dropna(subset=["Name"])
                clean_lov["Name"] = clean_lov["Name"].astype(str).str.strip()
                clean_lov = clean_lov[~clean_lov["Name"].isin(["MALE", "FEMALE", "LEARNERS' NAMES", "Student's Name"])]
                
                final_db = pd.merge(final_db, clean_lov, on="Name", how="left")
            except Exception as e:
                st.warning(f"Could not process LOV tab: {e}")

            st.success("✅ Masterlist, Attendance, Quarters, and LOV Merged Successfully!")
            
            # ==========================================
            # --- PHASE 2: THE SEARCH DASHBOARD ---
            # ==========================================
            st.divider()
            st.write("### 🔍 Student Search Dashboard")
            
            student_list = final_db["Name"].tolist()
            selected_student = st.selectbox("Search or Select a Student:", ["-- Select a Student --"] + student_list)
            
            if selected_student != "-- Select a Student --":
                student_data = final_db[final_db["Name"] == selected_student].iloc[0]
                
                st.subheader(f"🎓 {student_data.get('Name', '')}")
                st.write(f"**LRN:** {student_data.get('LRN', '')} &nbsp;|&nbsp; **Sex:** {student_data.get('Sex', '')} &nbsp;|&nbsp; **Age:** {student_data.get('Age', '')}")
                st.write(f"**Total Days Present:** {clean_num(student_data.get('Att_Total', 0))} / 197")
                
                st.write("---")
                st.write("#### 📊 Academic Performance")
                
                subjects = ["Filipino", "English", "Math", "Science", "AP", "Values", "TLE", "MAPEH"]
                grade_table = {
                    "Subject": subjects,
                    "Q1": [student_data.get(f"Q1_{sub}", "") for sub in subjects],
                    "Q2": [student_data.get(f"Q2_{sub}", "") for sub in subjects],
                    "Q3": [student_data.get(f"Q3_{sub}", "") for sub in subjects],
                    "Q4": [student_data.get(f"Q4_{sub}", "") for sub in subjects]
                }
                
                student_grades_df = pd.DataFrame(grade_table)
                st.dataframe(student_grades_df, hide_index=True, use_container_width=True)

                # ==========================================
                # --- PHASE 3: THE REPORT CARD GENERATOR ---
                # ==========================================
                st.divider()
                st.write("### 🖨️ Official Document Generation")

                school_days = {"Jun": 11, "Jul": 23, "Aug": 20, "Sep": 22, "Oct": 23, "Nov": 21, "Dec": 14, "Jan": 21, "Feb": 19, "Mar": 23, "Total": 197}
                
                def get_fg(q1, q2, q3, q4):
                    try:
                        grades = [float(q) for q in [q1, q2, q3, q4] if pd.notnull(q) and str(q).strip() != '']
                        if len(grades) == 4: return round(sum(grades) / 4)
                        return ""
                    except: return ""

                all_fgs = []
                subjects_map = [
                    ("Filipino", "Filipino"), ("English", "English"), ("Mathematics", "Math"),
                    ("Science", "Science"), ("Araling Panlipunan", "AP"), 
                    ("Edukasyon sa Pagpapakatao (ESP)", "Values"), ("Technology and Livelihood Education (TLE)", "TLE"), ("MAPEH", "MAPEH")
                ]
                
                for _, short_name in subjects_map:
                    fg = get_fg(student_data.get(f'Q1_{short_name}'), student_data.get(f'Q2_{short_name}'), student_data.get(f'Q3_{short_name}'), student_data.get(f'Q4_{short_name}'))
                    if fg != "": all_fgs.append(float(fg))
                
                general_average = round(sum(all_fgs) / len(all_fgs)) if len(all_fgs) == 8 else ""
                gen_avg_remarks = "Passed" if general_average != "" and general_average >= 75 else "Failed" if general_average != "" else ""

                sf9_html = f"""
                <html>
                <head>
                    <style>
                        body {{ font-family: "Times New Roman", Times, serif; font-size: 10px; margin: 0; padding: 0; color: black; line-height: 1.1; }}
                        .page {{ width: 210mm; min-height: 297mm; padding: 10mm; margin: auto; box-sizing: border-box; page-break-after: always; }}
                        .text-center {{ text-align: center; }}
                        .bold {{ font-weight: bold; }}
                        .header-block {{ margin-bottom: 10px; }}
                        .student-info {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 10px; font-size: 11px; }}
                        table {{ width: 100%; border-collapse: collapse; margin-bottom: 10px; text-align: center; font-size: 10px; }}
                        th, td {{ border: 1px solid black; padding: 3px; }}
                        .text-left {{ text-align: left; padding-left: 5px; }}
                        .indent {{ padding-left: 20px !important; font-style: italic; }}
                        .signature-block {{ margin-top: 15px; display: flex; justify-content: space-around; text-align: center; }}
                        
                        @media print {{ body {{ background: white; }} @page {{ size: A4 portrait; margin: 0; }} }}
                    </style>
                </head>
                <body>

                    <div class="page">
                        <div class="header-block text-center">
                            <div>School Form No. 9</div>
                            <div>Republic of the Philippines</div>
                            <div class="bold">Department of Education</div>
                            <div>Region I</div>
                            <div>SCHOOLS DIVISION OF EFILES CITY</div>
                            <div>FIRST DISTRICT</div>
                            <div class="bold" style="font-size: 13px; margin-top: 5px;">EFILES NATIONAL HIGH SCHOOL</div>
                        </div>

                        <div class="header-block text-center bold" style="font-size: 14px; margin-top: 15px;">
                            LEARNER'S PROGRESS REPORT CARD<br>
                            <span style="font-size: 10px; font-weight: normal;">School Year: 2025-2026</span>
                        </div>

                        <div class="student-info">
                            <div>
                                <strong>Name:</strong> {student_data.get('Name', '')}<br><br>
                                <strong>Age:</strong> {student_data.get('Age', '')}<br><br>
                                <strong>Sex:</strong> {student_data.get('Sex', '')}
                            </div>
                            <div>
                                <strong>LRN:</strong> {student_data.get('LRN', '')}<br><br>
                                <strong>Grade:</strong> 8 &nbsp;&nbsp;&nbsp; <strong>Section:</strong> MAKABANSA<br><br>
                                <strong>School ID:</strong> 1234567
                            </div>
                        </div>

                        <div style="margin-top: 10px; margin-bottom: 10px;">
                            <strong>Dear Parent,</strong><br>
                            This report card shows the ability and progress your child has made in the different learning areas as well as his/her core values. The school welcomes you should you desire to know more about your child's progress.
                        </div>

                        <div class="signature-block">
                            <div>
                                <div class="bold">JUAN A. DELA CRUZ</div>
                                <div style="font-size: 9px;">Adviser</div>
                            </div>
                            <div>
                                <div class="bold">PEDRO MABAIT, EdD</div>
                                <div style="font-size: 9px;">Principal IV</div>
                            </div>
                        </div>

                        <div class="header-block text-center bold" style="margin-top: 20px;">REPORT ON ATTENDANCE</div>

                        <table>
                            <tr>
                                <th class="text-left"></th>
                                <th>Jun</th><th>Jul</th><th>Aug</th><th>Sep</th><th>Oct</th><th>Nov</th><th>Dec</th><th>Jan</th><th>Feb</th><th>Mar</th><th class="bold">Total</th>
                            </tr>
                            <tr>
                                <td class="text-left">No. of school days</td>
                                <td>11</td><td>23</td><td>20</td><td>22</td><td>23</td><td>21</td><td>14</td><td>21</td><td>19</td><td>23</td><td class="bold">197</td>
                            </tr>
                            <tr>
                                <td class="text-left">No. of days present</td>
                                <td>{clean_num(student_data.get('Att_Jun', 0))}</td><td>{clean_num(student_data.get('Att_Jul', 0))}</td><td>{clean_num(student_data.get('Att_Aug', 0))}</td><td>{clean_num(student_data.get('Att_Sep', 0))}</td><td>{clean_num(student_data.get('Att_Oct', 0))}</td><td>{clean_num(student_data.get('Att_Nov', 0))}</td><td>{clean_num(student_data.get('Att_Dec', 0))}</td><td>{clean_num(student_data.get('Att_Jan', 0))}</td><td>{clean_num(student_data.get('Att_Feb', 0))}</td><td>{clean_num(student_data.get('Att_Mar', 0))}</td><td class="bold">{clean_num(student_data.get('Att_Total', 0))}</td>
                            </tr>
                            <tr>
                                <td class="text-left">No. of days absent</td>
                                <td>{school_days['Jun'] - clean_num(student_data.get('Att_Jun', 0))}</td><td>{school_days['Jul'] - clean_num(student_data.get('Att_Jul', 0))}</td><td>{school_days['Aug'] - clean_num(student_data.get('Att_Aug', 0))}</td><td>{school_days['Sep'] - clean_num(student_data.get('Att_Sep', 0))}</td><td>{school_days['Oct'] - clean_num(student_data.get('Att_Oct', 0))}</td><td>{school_days['Nov'] - clean_num(student_data.get('Att_Nov', 0))}</td><td>{school_days['Dec'] - clean_num(student_data.get('Att_Dec', 0))}</td><td>{school_days['Jan'] - clean_num(student_data.get('Att_Jan', 0))}</td><td>{school_days['Feb'] - clean_num(student_data.get('Att_Feb', 0))}</td><td>{school_days['Mar'] - clean_num(student_data.get('Att_Mar', 0))}</td><td class="bold">{school_days['Total'] - clean_num(student_data.get('Att_Total', 0))}</td>
                            </tr>
                        </table>

                        <div class="header-block text-center bold" style="margin-top: 15px;">PARENT'S/GUARDIAN'S SIGNATURE</div>
                        <div style="text-align: center; line-height: 1.8;">
                            1<sup>st</sup> Quarter __________________________________________<br>
                            2<sup>nd</sup> Quarter __________________________________________<br>
                            3<sup>rd</sup> Quarter __________________________________________<br>
                            4<sup>th</sup> Quarter __________________________________________
                        </div>

                        <div style="margin-top: 15px; border-top: 1px dashed black; padding-top: 10px;">
                            <div class="bold text-center" style="margin-bottom: 5px;">CERTIFICATE OF TRANSFER</div>
                            <div>Admitted to Grade: _______________________ Section: _______________________</div>
                            <div style="margin-top: 5px;">Eligible for Admission to Grade: _______________________</div>
                            
                            <div class="signature-block" style="margin-top: 15px;">
                                <div>
                                    <div class="bold">JUAN A. DELA CRUZ</div>
                                    <div style="font-size: 9px;">Teacher</div>
                                </div>
                                <div>
                                    <div class="bold">PEDRO MABAIT, EdD</div>
                                    <div style="font-size: 9px;">Principal</div>
                                </div>
                            </div>
                        </div>

                        <div style="margin-top: 10px; border-top: 1px dashed black; padding-top: 10px;">
                            <div class="bold text-center" style="margin-bottom: 5px;">CANCELLATION OF ELIGIBILITY TO TRANSFER</div>
                            <div>Admitted in: ____________________________________________________________________</div>
                            <div style="margin-top: 5px;">Date: _______________________</div>
                            
                            <div style="text-align: right; margin-top: 15px; padding-right: 40px;">
                                <div class="bold">________________________________</div>
                                <div style="font-size: 9px; padding-right: 35px;">Principal</div>
                            </div>
                        </div>
                    </div>

                    <div class="page">
                        <div class="student-info" style="margin-bottom: 10px;">
                            <div><strong>Name:</strong> {student_data.get('Name', '')}</div>
                            <div style="text-align: right;"><strong>LRN:</strong> {student_data.get('LRN', '')}</div>
                        </div>

                        <div class="header-block text-center bold">REPORT ON LEARNING PROGRESS AND ACHIEVEMENT</div>

                        <table>
                            <tr>
                                <th rowspan="2" class="text-left">Learning Areas</th>
                                <th colspan="4">Quarter</th>
                                <th rowspan="2">Final Grade</th>
                                <th rowspan="2">Remarks</th>
                            </tr>
                            <tr><th>1</th><th>2</th><th>3</th><th>4</th></tr>
                            """
                
                for full_name, short_name in subjects_map:
                    q1 = student_data.get(f'Q1_{short_name}', '')
                    q2 = student_data.get(f'Q2_{short_name}', '')
                    q3 = student_data.get(f'Q3_{short_name}', '')
                    q4 = student_data.get(f'Q4_{short_name}', '')
                    fg = get_fg(q1, q2, q3, q4)
                    remarks = "Passed" if fg != "" and float(fg) >= 75 else "Failed" if fg != "" else ""
                    
                    sf9_html += f"""
                            <tr>
                                <td class="text-left">{full_name}</td>
                                <td>{clean_num(q1) if pd.notnull(q1) else ''}</td><td>{clean_num(q2) if pd.notnull(q2) else ''}</td><td>{clean_num(q3) if pd.notnull(q3) else ''}</td><td>{clean_num(q4) if pd.notnull(q4) else ''}</td>
                                <td class="bold">{fg}</td><td>{remarks}</td>
                            </tr>"""
                    
                    if short_name == "MAPEH":
                        for sub_mapeh in ["Music", "Arts", "Physical Education", "Health"]:
                            sf9_html += f"""
                            <tr>
                                <td class="text-left indent">{sub_mapeh}</td>
                                <td></td><td></td><td></td><td></td><td></td><td></td>
                            </tr>"""

                sf9_html += f"""
                            <tr>
                                <td colspan="5" class="text-left bold" style="text-align: right; padding-right: 10px;">GENERAL AVERAGE</td>
                                <td class="bold">{general_average}</td>
                                <td class="bold">{gen_avg_remarks}</td>
                            </tr>
                        </table>

                        <div class="header-block text-center bold" style="margin-top: 25px;">REPORT ON LEARNER'S OBSERVED VALUES</div>

                        <table>
                            <tr>
                                <th rowspan="2">Core Values</th>
                                <th rowspan="2" class="text-left">Behavior Statements</th>
                                <th colspan="4">Quarter</th>
                            </tr>
                            <tr><th>1</th><th>2</th><th>3</th><th>4</th></tr>
                            <tr>
                                <td rowspan="2">1. Maka-Diyos</td>
                                <td class="text-left">Expresses one's spiritual beliefs while respecting the spiritual beliefs of others</td>
                                <td>{clean_txt(student_data.get('Q1_MD1'))}</td><td>{clean_txt(student_data.get('Q2_MD1'))}</td><td>{clean_txt(student_data.get('Q3_MD1'))}</td><td>{clean_txt(student_data.get('Q4_MD1'))}</td>
                            </tr>
                            <tr>
                                <td class="text-left">Shows adherence to ethical principles by upholding truth in undertaking</td>
                                <td>{clean_txt(student_data.get('Q1_MD2'))}</td><td>{clean_txt(student_data.get('Q2_MD2'))}</td><td>{clean_txt(student_data.get('Q3_MD2'))}</td><td>{clean_txt(student_data.get('Q4_MD2'))}</td>
                            </tr>
                            <tr>
                                <td rowspan="2">2. Makatao</td>
                                <td class="text-left">Is sensitive to individual, social and cultural differences; resists stereotyping people</td>
                                <td>{clean_txt(student_data.get('Q1_MT1'))}</td><td>{clean_txt(student_data.get('Q2_MT1'))}</td><td>{clean_txt(student_data.get('Q3_MT1'))}</td><td>{clean_txt(student_data.get('Q4_MT1'))}</td>
                            </tr>
                            <tr>
                                <td class="text-left">Demonstrates contributions toward solidarity</td>
                                <td>{clean_txt(student_data.get('Q1_MT2'))}</td><td>{clean_txt(student_data.get('Q2_MT2'))}</td><td>{clean_txt(student_data.get('Q3_MT2'))}</td><td>{clean_txt(student_data.get('Q4_MT2'))}</td>
                            </tr>
                            <tr>
                                <td>3. Makakalikasan</td>
                                <td class="text-left">Cares for the environment and utilizes resources wisely, judiciously, and economically</td>
                                <td>{clean_txt(student_data.get('Q1_MK'))}</td><td>{clean_txt(student_data.get('Q2_MK'))}</td><td>{clean_txt(student_data.get('Q3_MK'))}</td><td>{clean_txt(student_data.get('Q4_MK'))}</td>
                            </tr>
                            <tr>
                                <td rowspan="2">4. Makabansa</td>
                                <td class="text-left">Demonstrates pride in being a Filipino; exercises the rights and responsibilities of a Filipino citizen</td>
                                <td>{clean_txt(student_data.get('Q1_MB1'))}</td><td>{clean_txt(student_data.get('Q2_MB1'))}</td><td>{clean_txt(student_data.get('Q3_MB1'))}</td><td>{clean_txt(student_data.get('Q4_MB1'))}</td>
                            </tr>
                            <tr>
                                <td class="text-left">Demonstrates appropriate behavior in carrying out activities in the school, community, and country</td>
                                <td>{clean_txt(student_data.get('Q1_MB2'))}</td><td>{clean_txt(student_data.get('Q2_MB2'))}</td><td>{clean_txt(student_data.get('Q3_MB2'))}</td><td>{clean_txt(student_data.get('Q4_MB2'))}</td>
                            </tr>
                        </table>

                        NEW: DESCRIPTORS AND GRADING SCALE TABLES -->
                        <div style="display: grid; grid-template-columns: 1.2fr 0.8fr; gap: 15px; margin-top: 25px;">
                            <table style="margin-bottom: 0;">
                                <tr>
                                    <th class="text-center bold">Descriptors</th>
                                    <th class="text-center bold">Grading Scale</th>
                                    <th class="text-center bold">Remarks</th>
                                </tr>
                                <tr><td class="text-left">Outstanding</td><td>90-100</td><td>Passed</td></tr>
                                <tr><td class="text-left">Very Satisfactory</td><td>85-89</td><td>Passed</td></tr>
                                <tr><td class="text-left">Satisfactory</td><td>80-84</td><td>Passed</td></tr>
                                <tr><td class="text-left">Fairly Satisfactory</td><td>75-79</td><td>Passed</td></tr>
                                <tr><td class="text-left">Did Not Meet Expectations</td><td>Below 75</td><td>Failed</td></tr>
                            </table>

                            <table style="margin-bottom: 0;">
                                <tr>
                                    <th class="text-center bold">Marking</th>
                                    <th class="text-center bold">Non-numerical Rating</th>
                                </tr>
                                <tr><td>AO</td><td class="text-left">Always Observed</td></tr>
                                <tr><td>SO</td><td class="text-left">Sometimes Observed</td></tr>
                                <tr><td>RO</td><td class="text-left">Rarely Observed</td></tr>
                                <tr><td>NO</td><td class="text-left">Not Observed</td></tr>
                            </table>
                        </div>
                    </div>
                </body>
                </html>
                """
                
                safe_name = student_data.get('Name', 'Student').replace(' ', '_')
                
                st.download_button(
                    label=f"🖨️ Download Official SF9 for {student_data.get('Name', 'Student')}",
                    data=sf9_html,
                    file_name=f"SF9_{safe_name}.html",
                    mime="text/html",
                    type="primary"
                )

        except Exception as e:
            st.error(f"🚨 An error occurred during extraction: {e}")
