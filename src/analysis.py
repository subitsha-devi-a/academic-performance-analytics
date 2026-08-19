import pandas as pd


def analyze_data(file_path):

    # Read dataset
    if file_path.endswith(".csv"):
        df = pd.read_csv(file_path)
    else:
        df = pd.read_excel(file_path)

    # Remove completely empty rows
    df = df.dropna(how="all")

    # Find numeric subject columns automatically
    numeric_columns = df.select_dtypes(include="number").columns.tolist()

    # Remove ID-like numeric columns if present
    subject_columns = [
        col for col in numeric_columns
        if col.lower() not in ["student id", "student_id", "id"]
    ]

    # Calculate student average
    if subject_columns:
        df["Overall Average"] = df[subject_columns].mean(axis=1)

    # Overall statistics
    total_students = len(df)

    class_average = round(df["Overall Average"].mean(), 2)

    pass_count = (df["Overall Average"] >= 50).sum()

    pass_percentage = round(
        (pass_count / total_students) * 100, 2
    ) if total_students > 0 else 0

    # Top performer
    if total_students > 0:
        top_index = df["Overall Average"].idxmax()

        top_student = df.loc[top_index]

        top_student_id = top_student.iloc[0]

        top_score = round(
            top_student["Overall Average"], 2
        )
    else:
        top_student_id = "N/A"
        top_score = 0

    # Subject averages
    subject_averages = {}

    for subject in subject_columns:
        subject_averages[subject] = round(
            df[subject].mean(), 2
        )

    # Performance categories
    excellent = (df["Overall Average"] >= 90).sum()

    very_good = (
        (df["Overall Average"] >= 75) &
        (df["Overall Average"] < 90)
    ).sum()

    good = (
        (df["Overall Average"] >= 50) &
        (df["Overall Average"] < 75)
    ).sum()

    needs_improvement = (
        df["Overall Average"] < 50
    ).sum()

    performance_distribution = {
        "Excellent": int(excellent),
        "Very Good": int(very_good),
        "Good": int(good),
        "Needs Improvement": int(needs_improvement)
    }

    return {
        "data": df,
        "total_students": total_students,
        "class_average": class_average,
        "pass_percentage": pass_percentage,
        "top_student_id": top_student_id,
        "top_score": top_score,
        "subject_averages": subject_averages,
        "performance_distribution": performance_distribution,
        "subjects": subject_columns
    }