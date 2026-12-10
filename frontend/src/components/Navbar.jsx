import { Navbar, Nav, Container } from "react-bootstrap";
import { Link } from "react-router-dom";

function NavigationBar() {
  return (
    <Navbar
      bg="primary"
      variant="dark"
      expand="lg"
      className="shadow"
    >
      <Container>
        <Navbar.Brand as={Link} to="/">
          💰 AI Financial Planner
        </Navbar.Brand>

        <Navbar.Toggle aria-controls="navbar-nav" />

        <Navbar.Collapse id="navbar-nav">
          <Nav className="ms-auto">

            <Nav.Link as={Link} to="/">
              🏠 Home
            </Nav.Link>

            <Nav.Link as={Link} to="/create-plan">
              ➕ Create Plan
            </Nav.Link>

            <Nav.Link as={Link} to="/plans">
              📂 My Plans
            </Nav.Link>

            <Nav.Link as={Link} to="/advisor">
              🤖 AI Advisor
            </Nav.Link>

          </Nav>
        </Navbar.Collapse>
      </Container>
    </Navbar>
  );
}

export default NavigationBar;