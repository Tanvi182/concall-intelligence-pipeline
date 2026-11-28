
import { useState } from "react";
import Card from "react-bootstrap/Card";
import Button from "react-bootstrap/Button";
import Badge from "react-bootstrap/Badge";
import { Link } from "react-router";

function FilingCard({ filing }) {
  const [hovered, setHovered] = useState(false);
  const [buttonHovered, setButtonHovered] = useState(false);

  const companyName =
    filing.company || filing.nse_symbol || "Unknown Company";

  const exchange = filing.source || "Unknown Exchange";
  const status = filing.status || "Processed";

  const statusColors = {
    processed: "#198754",
    completed: "#198754",
    success: "#198754",
    failed: "#dc3545",
    error: "#dc3545",
    pending: "#f59e0b",
    processing: "#2563eb",
  };

  const statusColor =
    statusColors[status.toLowerCase()] || "#198754";

  const infoStyle = {
    display: "flex",
    alignItems: "center",
    gap: "13px",
    padding: "11px",
    borderRadius: "10px",
    transition: "all 0.25s ease",
    cursor: "default",
  };

  const iconStyle = {
    width: "38px",
    height: "38px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    background: "#eff6ff",
    borderRadius: "10px",
    fontSize: "17px",
    flexShrink: 0,
  };

  const infoItems = [
    {
      icon: "📊",
      label: "Financial Quarter",
      value: filing.quarter || "Not available",
    },
    {
      icon: "📅",
      label: "Conference Call Date",
      value: filing.call_date || "Not available",
    },
    {
      icon: "🏢",
      label: "Stock Exchange",
      value: exchange,
    },
  ];

  return (
    <Card
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        height: "100%",
        border: hovered
          ? "1px solid #93c5fd"
          : "1px solid #e5e7eb",
        borderRadius: "15px",
        overflow: "hidden",
        background: "#ffffff",
        transform: hovered ? "translateY(-7px)" : "translateY(0)",
        boxShadow: hovered
          ? "0 18px 35px rgba(15, 23, 42, 0.13)"
          : "0 3px 8px rgba(15, 23, 42, 0.05)",
        transition: "all 0.3s ease",
      }}
    >
      {/* Gradient accent */}
      <div
        style={{
          height: "4px",
          background: "linear-gradient(90deg, #2563eb, #06b6d4, #6366f1)",
        }}
      />

      <Card.Body style={{ padding: "22px" }}>
        {/* Header */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: "10px",
            marginBottom: "22px",
          }}
        >
          <div style={{ minWidth: 0 }}>
            {/* Exchange symbol */}
            <div
              style={{
                display: "inline-block",
                padding: "5px 9px",
                background: "#eff6ff",
                color: "#2563eb",
                fontSize: "10px",
                fontWeight: "800",
                letterSpacing: "1px",
                borderRadius: "5px",
                marginBottom: "10px",
              }}
            >
              {filing.nse_symbol || filing.scrip_code || "SYMBOL N/A"}
            </div>

            <Card.Title
              style={{
                fontSize: "clamp(20px, 4vw, 28px)",
                fontWeight: "700",
                color: hovered ? "#2563eb" : "#172033",
                margin: 0,
                transition: "color 0.25s ease",
                overflowWrap: "anywhere",
              }}
            >
              {companyName}
            </Card.Title>
          </div>

          {/* Status */}
          <Badge
            bg={null}
            style={{
              backgroundColor: `${statusColor}15`,
              color: statusColor,
              border: `1px solid ${statusColor}40`,
              padding: "7px 10px",
              borderRadius: "20px",
              fontSize: "10px",
              whiteSpace: "nowrap",
              flexShrink: 0,
            }}
          >
            ● {status}
          </Badge>
        </div>

        {/* Filing information */}
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "10px",
            marginBottom: "22px",
          }}
        >
          {infoItems.map((item) => (
            <div
              key={item.label}
              style={infoStyle}
              onMouseEnter={(e) => {
                e.currentTarget.style.background = "#f1f5f9";
                e.currentTarget.style.transform = "translateX(5px)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.background = "transparent";
                e.currentTarget.style.transform = "translateX(0)";
              }}
            >
              <div style={iconStyle}>{item.icon}</div>

              <div style={{ minWidth: 0 }}>
                <small style={{ color: "#64748b" }}>
                  {item.label}
                </small>

                <div
                  style={{
                    fontWeight: "600",
                    color: "#172033",
                    overflowWrap: "anywhere",
                  }}
                >
                  {item.value}
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Footer */}
        <div
          style={{
            borderTop: "1px solid #edf0f4",
            paddingTop: "17px",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "12px",
          }}
        >
          <span
            style={{
              fontSize: "10px",
              fontWeight: "600",
              color: "#64748b",
            }}
          >
            <span style={{ color: "#16a34a" }}>●</span>{" "}
            Concall Intelligence
          </span>

          {filing.id ? (
            <Button
              as={Link}
              to={`/filing/${filing.id}`}
              variant="primary"
              onMouseEnter={() => setButtonHovered(true)}
              onMouseLeave={() => setButtonHovered(false)}
              style={{
                border: "none",
                borderRadius: "8px",
                padding: "9px 15px",
                fontSize: "12px",
                fontWeight: "600",
                background: buttonHovered ? "#1d4ed8" : "#2563eb",
                transform: buttonHovered
                  ? "translateY(-2px)"
                  : "translateY(0)",
                boxShadow: buttonHovered
                  ? "0 5px 15px rgba(37, 99, 235, 0.3)"
                  : "none",
                transition: "all 0.25s ease",
              }}
            >
              View Details <span style={{ marginLeft: "7px" }}>→</span>
            </Button>
          ) : (
            <Button variant="secondary" disabled>
              Details unavailable
            </Button>
          )}
        </div>
      </Card.Body>
    </Card>
  );
}

export default FilingCard;
