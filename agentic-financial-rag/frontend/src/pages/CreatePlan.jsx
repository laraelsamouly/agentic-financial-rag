import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Card, Form, Button, Container, Row, Col } from "react-bootstrap";
import api from "../services/api";

function CreatePlan() {
  const navigate = useNavigate();

  const [goal, setGoal] = useState("");
  const [targetAmount, setTargetAmount] = useState("");
  const [deadline, setDeadline] = useState("");
  const [monthlyIncome, setMonthlyIncome] = useState("");

  const [bankStatement, setBankStatement] = useState(null);
  const [transactionHistory, setTransactionHistory] = useState(null);

  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!bankStatement || !transactionHistory) {
      alert("Please upload both CSV files.");
      return;
    }

    const formData = new FormData();

    formData.append("goal", goal);
    formData.append("target_amount", targetAmount);
    formData.append("deadline", deadline);
    formData.append("monthly_income", monthlyIncome);
    formData.append("bank_statement", bankStatement);
    formData.append("transaction_history", transactionHistory);

    try {
      setLoading(true);

      const response = await api.post("/set-plan", formData);

      console.log(response.data);

      // Navigate to the generated plan
      navigate(`/plan/${response.data.plan_id}`);

    } catch (error) {
      console.error(error);

      alert("Something went wrong. Check the console.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container className="mt-5">
      <Card className="shadow-lg p-4">
        <Card.Body>
          <h2 className="text-center mb-4">
            Create Financial Plan
          </h2>

          <Form onSubmit={handleSubmit}>

            <Row>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Financial Goal</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="Example: Buy a Car"
                    value={goal}
                    onChange={(e) => setGoal(e.target.value)}
                    required
                  />
                </Form.Group>
              </Col>

              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Target Amount ($)</Form.Label>
                  <Form.Control
                    type="number"
                    placeholder="20000"
                    value={targetAmount}
                    onChange={(e) => setTargetAmount(e.target.value)}
                    required
                  />
                </Form.Group>
              </Col>
            </Row>

            <Row>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Deadline</Form.Label>
                  <Form.Control
                    type="date"
                    value={deadline}
                    onChange={(e) => setDeadline(e.target.value)}
                    required
                  />
                </Form.Group>
              </Col>

              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Monthly Income ($)</Form.Label>
                  <Form.Control
                    type="number"
                    placeholder="6000"
                    value={monthlyIncome}
                    onChange={(e) => setMonthlyIncome(e.target.value)}
                    required
                  />
                </Form.Group>
              </Col>
            </Row>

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
                onChange={(e) => setTransactionHistory(e.target.files[0])}
                required
              />
            </Form.Group>

            <div className="text-center">
              <Button
                size="lg"
                variant="primary"
                type="submit"
                disabled={loading}
              >
                {loading ? "Generating..." : "Generate Financial Plan"}
              </Button>
            </div>

          </Form>
        </Card.Body>
      </Card>
    </Container>
  );
}

export default CreatePlan;