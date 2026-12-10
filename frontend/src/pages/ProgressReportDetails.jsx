import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";

import {
  Container,
  Row,
  Col,
  Card,
  Button,
  Alert,
  Spinner,
  ListGroup,
} from "react-bootstrap";

import ExpenseChart from "../components/ExpenseChart";
import { API_BASE_URL } from "../services/api";

export default function ProgressReportDetails() {
  const { reportId } = useParams();
  const navigate = useNavigate();

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchReport = async () => {
      try {
        const response = await fetch(
          `${API_BASE_URL}/progress-reports/${reportId}`
        );

        if (!response.ok) {
          throw new Error("Failed to load report.");
        }

        const data = await response.json();
        setReport(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchReport();
  }, [reportId]);

  if (loading) {
    return (
      <Container className="text-center mt-5">
        <Spinner animation="border" />
      </Container>
    );
  }

  if (error) {
    return (
      <Container className="mt-5">
        <Alert variant="danger">{error}</Alert>
      </Container>
    );
  }

  return (
    <Container className="my-5">

      <Button
        variant="secondary"
        className="mb-4"
        onClick={() => navigate(-1)}
      >
        ← Back
      </Button>

      <h2 className="mb-4"   style={{ color: "#000" }}>
        📅 Week {report.week_number} Report
      </h2>

      <Row className="mb-4">

        <Col md={4}>
          <Card className="text-center shadow">
            <Card.Body>
              <Card.Title>Status</Card.Title>
              <h4>{report.overall_status}</h4>
            </Card.Body>
          </Card>
        </Col>

        <Col md={4}>
          <Card className="text-center shadow">
            <Card.Body>
              <Card.Title>Goal Progress</Card.Title>
              <h4>{report.goal_progress}%</h4>
            </Card.Body>
          </Card>
        </Col>

        <Col md={4}>
          <Card className="text-center shadow">
            <Card.Body>
              <Card.Title>Risk Level</Card.Title>
              <h4>{report.risk_level}</h4>
            </Card.Body>
          </Card>
        </Col>

      </Row>

      <Row className="mb-4">

        <Col md={3}>
          <Card className="text-center shadow">
            <Card.Body>
              <Card.Title>Income</Card.Title>
              <h4>${report.analysis.income}</h4>
            </Card.Body>
          </Card>
        </Col>

        <Col md={3}>
          <Card className="text-center shadow">
            <Card.Body>
              <Card.Title>Expenses</Card.Title>
              <h4>${report.analysis.expenses}</h4>
            </Card.Body>
          </Card>
        </Col>

        <Col md={3}>
          <Card className="text-center shadow">
            <Card.Body>
              <Card.Title>Savings</Card.Title>
              <h4>${report.analysis.savings}</h4>
            </Card.Body>
          </Card>
        </Col>

        <Col md={3}>
          <Card className="text-center shadow">
            <Card.Body>
              <Card.Title>Remaining</Card.Title>
              <h4>${report.analysis.remaining_income}</h4>
            </Card.Body>
          </Card>
        </Col>

      </Row>

      <Card className="shadow mb-4">
        <Card.Body>

          <h3>Expense Breakdown</h3>

          <div
            style={{
              maxWidth: "500px",
              margin: "20px auto",
            }}
          >
            <ExpenseChart
              categories={report.analysis.expense_categories}
            />
          </div>

          <ListGroup className="mt-4">
            {Object.entries(report.analysis.expense_categories).map(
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

      <Card className="shadow mb-4">
        <Card.Body>

          <h3>AI Insights</h3>

          {report.analysis.insights.map((item, index) => (
            <Alert
              key={index}
              variant="success"
            >
              {item}
            </Alert>
          ))}

        </Card.Body>
      </Card>

      <Card className="shadow mb-4">
        <Card.Body>

          <h3>Recommendations</h3>

          <ListGroup className="mb-4">
            {report.recommendations.map((item, index) => (
              <ListGroup.Item key={index}>
                {item}
              </ListGroup.Item>
            ))}
          </ListGroup>

          <h3>Warnings</h3>

          {report.warnings.map((item, index) => (
            <Alert
              key={index}
              variant="warning"
            >
              {item}
            </Alert>
          ))}

        </Card.Body>
      </Card>

    </Container>
  );
}