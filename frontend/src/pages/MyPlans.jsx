import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Container,
  Row,
  Col,
  Card,
  Button,
  Spinner,
  Alert,
} from "react-bootstrap";
import { API_BASE_URL } from "../services/api";

export default function MyPlans() {
  const navigate = useNavigate();

  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchPlans();
  }, []);

  const fetchPlans = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/plans`);

      if (!response.ok) {
        throw new Error("Failed to load plans.");
      }

      const data = await response.json();
      setPlans(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <Container className="text-center mt-5">
        <Spinner animation="border" />
        <h3 className="mt-3">Loading Plans...</h3>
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

      <h1
  className="fw-bold text-center mb-5"
  style={{
    color: "#212529",
    fontWeight: "700",
  }}
>
  📁 My Financial Plans
</h1>

      {plans.length === 0 ? (
        <Alert variant="info">
          You don't have any financial plans yet.
        </Alert>
      ) : (
        <Row>
          {plans.map((plan) => (
            <Col md={6} className="mb-4" key={plan.id}>
              <Card className="shadow h-100">
                <Card.Body>

                  <Card.Title>
                    🎯 {plan.goal}
                  </Card.Title>

                  <hr />

                  <p>
                    <strong>Target:</strong> $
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

                  <div className="d-flex gap-2 mt-4">

                    <Button
                      variant="primary"
                      onClick={() =>
                        navigate(`/plan/${plan.id}`)
                      }
                    >
                      View Plan
                    </Button>

                    <Button
                      variant="success"
                      onClick={() =>
                        navigate(`/track-progress/${plan.id}`)
                      }
                    >
                      Track Progress
                    </Button>

                  </div>

                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
      )}

    </Container>
  );
}