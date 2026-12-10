import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";

import {
  Container,
  Row,
  Col,
  Card,
  Button,
  Alert,
  ListGroup,
} from "react-bootstrap";

import ExpenseChart from "../components/ExpenseChart";
import { API_BASE_URL } from "../services/api";

export default function PlanDetails() {
  const { planId } = useParams();
  const navigate = useNavigate();

  const [planData, setPlanData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchPlan = async () => {
      try {
        const response = await fetch(
          `${API_BASE_URL}/plans/${planId}`
        );

        if (!response.ok) {
          throw new Error("Failed to load financial plan.");
        }

        const data = await response.json();
        setPlanData(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchPlan();
  }, [planId]);

  if (loading) {
    return (
      <Container className="text-center mt-5">
        <h2>Loading your financial plan...</h2>
      </Container>
    );
  }

  if (error) {
    return (
      <Container className="text-center mt-5">
        <Alert variant="danger">{error}</Alert>
      </Container>
    );
  }

  const { plan, financial_analysis, goal_plan } = planData;

  return (
    <Container className="my-5">

      <Button
        variant="secondary"
        className="mb-4"
        onClick={() => navigate("/")}
      >
        ← Back
      </Button>
      <Button
    variant="primary"
    className="ms-2 mb-4"
    onClick={() => navigate(`/track-progress/${plan.id}`)}
>
    Track Progress
</Button>
<Button
    variant="info"
    className="ms-2 mb-4"
    onClick={() => navigate(`/plans/${plan.id}/reports`)}
>
    📊 Weekly Reports
</Button>


      {/* Goal Card */}

      <Card className="shadow mb-4">
        <Card.Body>
          <h2
  className="fw-bold text-dark text-center"
  style={{ color: "#212529" }}
>
  🎯 Financial Goal
</h2>
          <hr />

          <p><strong>Goal:</strong> {plan.goal}</p>

          <p>
            <strong>Target Amount:</strong> $
            {plan.target_amount.toLocaleString()}
          </p>

          <p>
            <strong>Monthly Income:</strong> $
            {plan.monthly_income.toLocaleString()}
          </p>

          <p>
            <strong>Deadline:</strong>{" "}
            {new Date(plan.deadline).toLocaleDateString()}
          </p>
        </Card.Body>
      </Card>

      {/* Summary Cards */}

      <Row className="mb-4">

        <Col md={3}>
          <Card className="shadow text-center">
            <Card.Body>
              <Card.Title>💰 Income</Card.Title>
              <h3>${financial_analysis.income.toLocaleString()}</h3>
            </Card.Body>
          </Card>
        </Col>

        <Col md={3}>
          <Card className="shadow text-center">
            <Card.Body>
              <Card.Title>💸 Expenses</Card.Title>
              <h3>${financial_analysis.expenses.toLocaleString()}</h3>
            </Card.Body>
          </Card>
        </Col>

        <Col md={3}>
          <Card className="shadow text-center">
            <Card.Body>
              <Card.Title>💵 Savings</Card.Title>
              <h3>${financial_analysis.savings.toLocaleString()}</h3>
            </Card.Body>
          </Card>
        </Col>

        <Col md={3}>
          <Card className="shadow text-center">
            <Card.Body>
              <Card.Title>🏦 Remaining</Card.Title>
              <h3>${financial_analysis.remaining_income.toLocaleString()}</h3>
            </Card.Body>
          </Card>
        </Col>

      </Row>

      {/* Expense Chart */}

      <Card className="shadow mb-4">
        <Card.Body>

          <h3>📊 Expense Breakdown</h3>

          <div
            style={{
              maxWidth: "500px",
              margin: "20px auto",
            }}
          >
            <ExpenseChart
              categories={financial_analysis.expense_categories}
            />
          </div>

          <ListGroup className="mt-4">
            {Object.entries(financial_analysis.expense_categories).map(
              ([category, amount]) => (
                <ListGroup.Item
                  key={category}
                  className="d-flex justify-content-between"
                >
                  <strong>{category}</strong>

                  <span>${amount}</span>
                </ListGroup.Item>
              )
            )}
          </ListGroup>

        </Card.Body>
      </Card>

      {/* Insights */}

      <Card className="shadow mb-4">
        <Card.Body>

          <h3>🤖 AI Insights</h3>

          {financial_analysis.insights.map((item, index) => (
            <Alert
              key={index}
              variant="success"
            >
              {item}
            </Alert>
          ))}

        </Card.Body>
      </Card>

      {/* Goal Plan */}

      <Card className="shadow mb-4">
        <Card.Body>

          <h3>🚀 AI Goal Plan</h3>

          <p>
            <strong>Goal Summary:</strong>
          </p>

          <Alert variant="info">
            {goal_plan.goal_summary}
          </Alert>

          <p>
            <strong>Estimated Timeline:</strong>
          </p>

          <Alert variant="primary">
            {goal_plan.estimated_timeline}
          </Alert>

          <Row className="mb-4">

            <Col md={6}>
              <Card bg="light">
                <Card.Body>

                  <Card.Title>
                    Monthly Savings Target
                  </Card.Title>

                  <h4>
                    $
                    {goal_plan.monthly_savings_target.toLocaleString()}
                  </h4>

                </Card.Body>
              </Card>
            </Col>

            <Col md={6}>
              <Card bg="light">
                <Card.Body>

                  <Card.Title>
                    Maximum Monthly Spending
                  </Card.Title>

                  <h4>
                    $
                    {goal_plan.maximum_monthly_spending.toLocaleString()}
                  </h4>

                </Card.Body>
              </Card>
            </Col>

          </Row>

          <h4>Recommended Spending Adjustments</h4>

          <ListGroup className="mb-4">
            {goal_plan.spending_adjustments.map((item, index) => (
              <ListGroup.Item key={index}>
                {item}
              </ListGroup.Item>
            ))}
          </ListGroup>

          <h4>Monthly Checklist</h4>

          <ListGroup className="mb-4">
            {goal_plan.monthly_checklist.map((item, index) => (
              <ListGroup.Item key={index}>
                ✅ {item}
              </ListGroup.Item>
            ))}
          </ListGroup>

          <h4>Risk Warnings</h4>

          {goal_plan.risk_warnings.map((item, index) => (
            <Alert
              key={index}
              variant="warning"
            >
              ⚠ {item}
            </Alert>
          ))}

          <h4 className="mt-4">
            Success Indicators
          </h4>

          {goal_plan.success_indicators.map((item, index) => (
            <Alert
              key={index}
              variant="success"
            >
              ✔ {item}
            </Alert>
          ))}

        </Card.Body>
      </Card>

    </Container>
  );
}