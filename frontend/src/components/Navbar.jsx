import { Navbar as BootstrapNavbar, Container } from "react-bootstrap";
import { Link } from "react-router";

function Navbar() {
  return (
    <BootstrapNavbar bg="dark" variant="dark">
      <Container>
        <BootstrapNavbar.Brand as={Link} to="/">
          Concall Intelligence
        </BootstrapNavbar.Brand>
      </Container>
    </BootstrapNavbar>
  );
}

export default Navbar;