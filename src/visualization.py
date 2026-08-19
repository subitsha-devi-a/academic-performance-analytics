import matplotlib.pyplot as plt
import os


def create_charts(
    subject_averages,
    performance_distribution,
    output_folder
):

    # Create folder if it doesn't exist
    os.makedirs(output_folder, exist_ok=True)

    # --------------------------------
    # 1. SUBJECT AVERAGE BAR CHART
    # --------------------------------

    subjects = list(subject_averages.keys())
    averages = list(subject_averages.values())

    plt.figure(figsize=(9, 5))

    bars = plt.bar(subjects, averages)

    plt.title("Subject-wise Average Performance")
    plt.xlabel("Subjects")
    plt.ylabel("Average Score")

    plt.ylim(0, 100)

    plt.xticks(rotation=30)

    # Add values on bars
    for bar, value in zip(bars, averages):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1,
            str(value),
            ha="center"
        )

    plt.tight_layout()

    bar_path = os.path.join(
        output_folder,
        "subject_average.png"
    )

    plt.savefig(bar_path)

    plt.close()

    # --------------------------------
    # 2. PERFORMANCE PIE CHART
    # --------------------------------

    labels = []
    values = []

    for label, value in performance_distribution.items():

        if value > 0:
            labels.append(label)
            values.append(value)

    plt.figure(figsize=(7, 7))

    plt.pie(
        values,
        labels=labels,
        autopct="%1.1f%%",
        startangle=90
    )

    plt.title("Student Performance Distribution")

    plt.tight_layout()

    pie_path = os.path.join(
        output_folder,
        "performance_distribution.png"
    )

    plt.savefig(pie_path)

    plt.close()

    return {
        "bar_chart": bar_path,
        "pie_chart": pie_path
    }