import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
} from "chart.js";

import { Pie } from "react-chartjs-2";

ChartJS.register(
  ArcElement,
  Tooltip,
  Legend
);

function ExpenseChart({ categories }) {
  const data = {
    labels: Object.keys(categories),

    datasets: [
      {
        label: "Expenses",

        data: Object.values(categories),

        backgroundColor: [
          "#3B82F6", // Blue
          "#10B981", // Emerald
          "#F59E0B", // Amber
          "#EF4444", // Red
          "#8B5CF6", // Purple
          "#06B6D4", // Cyan
          "#EC4899", // Pink
          "#84CC16", // Lime
          "#F97316", // Orange
          "#6366F1", // Indigo
        ],

        borderColor: "#ffffff",
        borderWidth: 2,

        hoverOffset: 18,
      },
    ],
  };

  const options = {
    responsive: true,

    plugins: {
      legend: {
        position: "top",

        labels: {
          boxWidth: 18,
          padding: 20,
          font: {
            size: 13,
            weight: "bold",
          },
        },
      },

      tooltip: {
        callbacks: {
          label: function (context) {
            return `${context.label}: $${context.raw.toLocaleString()}`;
          },
        },
      },
    },
  };

  return <Pie data={data} options={options} />;
}

export default ExpenseChart;