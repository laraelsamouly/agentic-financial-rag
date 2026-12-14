import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Container,
  Card,
  Button,
  Form,
  Row,
  Col,
  ProgressBar,
  Alert,
  Spinner,
  Badge,
  ListGroup,
} from "react-bootstrap";
import { API_BASE_URL } from "../services/api";

export default function TrackProgress() {
  const { planId } = useParams();
  const navigate = useNavigate();

  // Debugging
  console.log("================================");
  console.log("Current URL:", window.location.href);
  console.log("Route planId:", planId);
  console.log("================================");

  const [weekNumber, setWeekNumber] = useState("");
  const [bankStatement, setBankStatement] = useState(null);
  const [transactionHistory, setTransactionHistory] = useState(null);

  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!planId) {
      setError("No Plan ID found. Please go back to your plan and click 'Track Progress' again.");
      return;
    }

    if (!bankStatement || !transactionHistory) {
      setError("Please upload both CSV files.");
      return;
    }

    setLoading(true);
    setError("");

    console.log("Sending plan_id:", planId);

    const formData = new FormData();

    formData.append("plan_id", planId);
    formData.append("week_number", weekNumber);
    formData.append("bank_statement", bankStatement);
    formData.append("transaction_history", transactionHistory);

    try {
      const response = await fetch(
        `${API_BASE_URL}/track-progress`,
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Something went wrong.");
      }
      console.log(data.progress);  

      setProgress(data.progress);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container
      className="my-5"
      style={{ maxWidth: "800px" }}
    >
      <Button
        variant="secondary"
        className="mb-4"
        onClick={() => navigate(-1)}
      >
        ← Back
      </Button>

      <Card className="shadow">
        <Card.Body className="fw-bold text-dark">
          <h2
  className="fw-bold mb-4"
  style={{
    color: "#212529",
    fontSize: "2rem",
  }}
>
  📈 Track Weekly Progress
</h2>

          <Alert variant="secondary">
            <strong>Plan ID:</strong> {planId || "NOT FOUND"}
          </Alert>

          <Form onSubmit={handleSubmit}>
            <Form.Group className="mb-3">
              <Form.Label>Week Number</Form.Label>

              <Form.Control
                type="number"
                min="1"
                value={weekNumber}
                onChange={(e) => setWeekNumber(e.target.value)}
                required
              />
            </Form.Group>

            <Form.Group className="mb-3">
              <Form.Label>Bank Statement (.csv)</Form.Label>

              <Form.Control
                type="file"
                accept=".csv"
                onChange={(e) => setBankStatement(e.target.files[0])}
                required
              />
            </Form.Group>

            <Form.Group className="mb-4">
              <Form.Label>Transaction History (.csv)</Form.Label>

              <Form.Control
                type="file"
                accept=".csv"
                onChange={(e) =>
                  setTransactionHistory(e.target.files[0])
                }
                required
              />
            </Form.Group>

            <Button
              type="submit"
              disabled={loading}
            >
              {loading ? (
                <>
                  <Spinner
                    animation="border"
                    size="sm"
                    className="me-2"
                  />
                  Tracking...
                </>
              ) : (
                "Track Progress"
              )}
            </Button>
          </Form>
        </Card.Body>
      </Card>

      {error && (
        <Alert
          variant="danger"
          className="mt-4"
        >
          {error}
        </Alert>
      )}

        {progress && (
        <Card className="shadow-lg border-0 mt-5">
          <Card.Body className="p-5">
            <div className="d-flex justify-content-between align-items-center mb-4">
              <div>
                <h2 className="fw-bold text-dark mb-1">
                 🤖 AI Progress Report
                 </h2>

                <p className="text-muted mb-0">
                  Here's how you're doing this week based on your financial data.
                </p>
              </div>

              <span className="badge bg-primary fs-6 px-3 py-2">
                Week {weekNumber}
              </span>
            </div>

            <hr />

            <Row className="g-4 mb-5">

  <Col md={6} lg={3}>
    <Card
      className="border-0 shadow h-100 rounded-4 text-white"
      style={{ background: "linear-gradient(135deg,#2563eb,#1d4ed8)" }}
    >
      <Card.Body className="text-center py-4">
        <div style={{ fontSize: "2rem" }}>📊</div>

        <h6 className="text-uppercase mt-2">
          Overall Status
        </h6>

        <h3 className="fw-bold mt-3">
          {progress.overall_status || "N/A"}
        </h3>
      </Card.Body>
    </Card>
  </Col>

  <Col md={6} lg={3}>
    <Card
      className="border-0 shadow h-100 rounded-4 text-white"
      style={{ background: "linear-gradient(135deg,#16a34a,#15803d)" }}
    >
      <Card.Body className="text-center py-4">

        <div style={{ fontSize: "2rem" }}>🎯</div>

        <h6 className="text-uppercase mt-2">
          Goal Progress
        </h6>

        <h3 className="fw-bold mt-3">
          {progress.goal_progress ?? 0}%
        </h3>

        <ProgressBar
          now={progress.goal_progress ?? 0}
          variant="success"
          style={{ height: "14px" }}
          className="rounded-pill mt-4"
        />

      </Card.Body>
    </Card>
  </Col>

  <Col md={6} lg={3}>
    <Card
      className="border-0 shadow h-100 rounded-4"
      style={{ background: "linear-gradient(135deg,#fbbf24,#f59e0b)" }}
    >
      <Card.Body className="text-center py-4">

        <div style={{ fontSize: "2rem" }}>⚠️</div>

        <h6 className="text-uppercase">
          Risk Level
        </h6>

        <h3 className="fw-bold mt-3">
          {progress.risk_level || "N/A"}
        </h3>

      </Card.Body>
    </Card>
  </Col>

  <Col md={6} lg={3}>
  <Card
    className="border-0 shadow h-100 rounded-4 text-white"
    style={{ background: "linear-gradient(135deg,#7c3aed,#6d28d9)" }}
  >
    <Card.Body className="text-center py-4">
      <div style={{ fontSize: "2rem" }}>💡</div>

      <h6 className="text-uppercase mt-2">
        Recommendations
      </h6>

      <h3 className="fw-bold mt-3">
        {progress.recommendations?.length ?? 0}
      </h3>

      <small>AI Suggestions</small>
    </Card.Body>
  </Card>
</Col>

</Row>
<Row className="mt-4">
  <Col>
    <Card className="border-0 shadow rounded-4">
      <Card.Body>
        <h3 className="fw-bold mb-4">
          💡 AI Recommendations
        </h3>

        <ListGroup variant="flush">
          {progress.recommendations?.map((item, index) => (
            <ListGroup.Item
              key={index}
              className="border-0 mb-3 rounded-3 bg-success bg-opacity-10"
            >
              <strong>Recommendation {index + 1}</strong>

              <br />

              {item}
            </ListGroup.Item>
          ))}
        </ListGroup>
      </Card.Body>
    </Card>
  </Col>
</Row>
<Row className="mt-4">
  <Col>
    <Card className="border-0 shadow rounded-4">
      <Card.Body>
        <h3 className="fw-bold mb-4">
          ⚠️ Financial Warnings
        </h3>

        <ListGroup variant="flush">
          {progress.warnings?.map((warning, index) => (
            <ListGroup.Item
              key={index}
              className="border-0 mb-3 rounded-3 bg-danger bg-opacity-10"
            >
              <strong>Warning {index + 1}</strong>
              <br />
              {warning}
            </ListGroup.Item>
          ))}
        </ListGroup>
      </Card.Body>
    </Card>
  </Col>
</Row>
          </Card.Body>
        </Card>
      )}
    </Container>
  );
}

