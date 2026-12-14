import { Link } from "react-router-dom";

function Home() {
  return (
    <div
      className="container vh-100 d-flex align-items-center justify-content-center"
    >
      <div className="text-center">

        <h1 className="display-3 fw-bold text-primary mb-4">
          💰 AI Financial Planner
        </h1>

        <p className="lead text-secondary mb-5">
          Create personalized financial plans, monitor your spending,
          and track your progress toward your goals with AI-powered insights.
        </p>

        <div className="d-grid gap-3 col-md-5 mx-auto">

          <Link
            to="/create-plan"
            className="btn btn-primary btn-lg"
          >
            ➕ Create Financial Plan
          </Link>

          <Link
            to="/plans"
            className="btn btn-outline-primary btn-lg"
          >
            📂 My Plans
          </Link>

          <Link
            to="/advisor"
            className="btn btn-outline-dark btn-lg"
          >
            🤖 Ask the AI Advisor
          </Link>

        </div>

      </div>
    </div>
  );
}

export default Home;