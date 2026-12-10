import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";

import {
    Container,
    Card,
    Button,
    Alert,
    Spinner,
    Badge,
} from "react-bootstrap";
import { API_BASE_URL } from "../services/api";

export default function WeeklyReports() {

    const { planId } = useParams();
    const navigate = useNavigate();

    const [reports, setReports] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {

        const fetchReports = async () => {

            try {

                const response = await fetch(
                    `${API_BASE_URL}/plans/${planId}/progress-reports`
                );

                if (!response.ok) {
                    throw new Error("Failed to load reports.");
                }

                const data = await response.json();

                setReports(data);

            } catch (err) {

                setError(err.message);

            } finally {

                setLoading(false);

            }
        };

        fetchReports();

    }, [planId]);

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
                <Alert variant="danger">
                    {error}
                </Alert>
            </Container>
        );
    }

    return (

        <Container className="my-5">

            <Button
                variant="secondary"
                className="mb-4"
                onClick={() => navigate(`/plan/${planId}`)}
            >
                ← Back
            </Button>

            <h2 className="mb-4"   style={{ color: "#000" }}>
                📊 Weekly Reports
            </h2>

            {reports.map((report) => (

                <Card
                    className="shadow mb-3"
                    key={report.report_id}
                >
                    <Card.Body>

                        <h4>
                            Week {report.week_number}
                        </h4>

                        <p>
                            <strong>Status:</strong>{" "}
                            <Badge
                                bg={
                                    report.overall_status === "On Track"
                                        ? "success"
                                        : "danger"
                                }
                            >
                                {report.overall_status}
                            </Badge>
                        </p>

                        <p>
                            <strong>Goal Progress:</strong>{" "}
                            {report.goal_progress}%
                        </p>

                        <p>
                            <strong>Risk Level:</strong>{" "}
                            {report.risk_level}
                        </p>

                        <p>
                            <strong>Date:</strong>{" "}
                            {new Date(report.created_at).toLocaleDateString()}
                        </p>

                        <Button
                            onClick={() =>
                                navigate(`/progress-report/${report.report_id}`)
                            }
                        >
                            View Report
                        </Button>

                    </Card.Body>
                </Card>

            ))}

        </Container>

    );
}