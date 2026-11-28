
import { useEffect, useState } from "react";
import { Container, Row, Col, Alert } from "react-bootstrap";

import { getFilings } from "../features/api";
import { connectWebSocket } from "../features/websocket";

import FilingCard from "../components/FillingCard";
import Loading from "../components/Loading";

function Dashboard() {
  const [filings, setFilings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Create a unique key for each filing
  const getFilingKey = (filing) => {
    if (filing.id) return String(filing.id);

    return [
      filing.nse_symbol || filing.scrip_code || filing.company || "unknown",
      filing.call_date || "unknown-date",
      filing.source_url || filing.attachment_url || filing.url || "",
    ].join("_");
  };

  // Sort filings by date, newest first
  const sortFilings = (data) => {
    return [...data].sort((a, b) => {
      const dateA = new Date(a.call_date || 0).getTime();
      const dateB = new Date(b.call_date || 0).getTime();

      return dateB - dateA;
    });
  };

  // Fetch filings from FastAPI
  useEffect(() => {
    let isMounted = true;

    const fetchData = async () => {
      try {
        setError("");

        const response = await getFilings();

        // Handle different possible API response structures
        const data =
          response.data?.summaries ??
          response.data?.filings ??
          response.data;

        if (!Array.isArray(data)) {
          throw new Error("Backend did not return a filing list.");
        }

        if (isMounted) {
          setFilings((previous) => {
            // Merge fetched data with any WebSocket data
            const merged = new Map();

            data.forEach((filing) => {
              merged.set(getFilingKey(filing), filing);
            });

            previous.forEach((filing) => {
              merged.set(getFilingKey(filing), filing);
            });

            return sortFilings(Array.from(merged.values()));
          });
        }
      } catch (err) {
        console.error("Fetch error:", err);

        if (isMounted) {
          setError(
            err.message || "Unable to fetch filings from backend."
          );
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    fetchData();

    // Connect to WebSocket for live updates
    const socket = connectWebSocket((message) => {
      try {
        // Handle JSON if the WebSocket helper sends raw strings
        const parsedMessage =
          typeof message === "string"
            ? JSON.parse(message)
            : message;

        if (parsedMessage?.event !== "new_summary") {
          return;
        }

        const newSummary = parsedMessage.data;

        if (!newSummary) {
          return;
        }

        setFilings((previous) => {
          const key = getFilingKey(newSummary);

          const exists = previous.some(
            (filing) => getFilingKey(filing) === key
          );

          let updated;

          if (exists) {
            updated = previous.map((filing) =>
              getFilingKey(filing) === key
                ? { ...filing, ...newSummary }
                : filing
            );
          } else {
            updated = [...previous, newSummary];
          }

          return sortFilings(updated);
        });
      } catch (err) {
        console.error("WebSocket message error:", err);
      }
    });

    // Disconnect WebSocket when Dashboard unmounts
    return () => {
      isMounted = false;
      socket?.close();
    };
  }, []);

  // Loading state
  if (loading) {
    return <Loading />;
  }

  return (
    <Container className="py-4">
      <h2>Filing Dashboard</h2>

      <p className="text-muted">
        Monitor recent corporate conference call filings.
      </p>

      {/* Error message */}
      {error && (
        <Alert variant="danger">
          {error}
        </Alert>
      )}

      {/* Empty state */}
      {!error && filings.length === 0 && (
        <Alert variant="info">
          No filings available yet.
        </Alert>
      )}

      {/* Filing cards */}
      {filings.length > 0 && (
        <Row className="g-4 mt-2">
          {filings.map((filing) => (
            <Col
              key={getFilingKey(filing)}
              md={6}
              lg={4}
            >
              <FilingCard filing={filing} />
            </Col>
          ))}
        </Row>
      )}
    </Container>
  );
}

export default Dashboard;
