import Badge from "react-bootstrap/Badge";

function StatusBadge({ status }) {
  const colors = {
    completed: "success",
    processing: "warning",
    failed: "danger",
    discovered: "secondary",
  };

  return (
    <Badge bg={colors[status] || "secondary"}>
      {status || "Unknown"}
    </Badge>
  );
}

export default StatusBadge;