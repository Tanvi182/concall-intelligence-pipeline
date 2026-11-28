import { useEffect, useState } from "react";
import { useParams } from "react-router";
import { getFilingById } from "../features/api";
import { Alert, Container } from "react-bootstrap";

function FilingDetails() {
  const { id } = useParams();

  const [filing, setFiling] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    async function fetchFiling() {
      try {
        const response = await getFilingById(id);
        setFiling(response.data.summary);
      } catch (err) {
        console.error(err);
        setError("Unable to load filing details.");
      }
    }

    if (id) {
      fetchFiling();
    }
  }, [id]);

  if (error) {
    return <Alert variant="danger">{error}</Alert>;
  }

  if (!filing) {
    return <Container className="py-4">Loading filing...</Container>;
  }

  return (
    <Container className="py-4">
      <h2>{filing.nse_symbol}</h2>
      <p>Call Date: {filing.call_date}</p>
      <p>Source: {filing.source_url}</p>
    </Container>
  );
}

export default FilingDetails;