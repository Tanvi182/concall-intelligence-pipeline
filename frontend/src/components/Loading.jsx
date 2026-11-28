import Spinner from "react-bootstrap/Spinner";

function Loading() {
  return (
    <div className="text-center my-5">
      <Spinner animation="border" />
      <p className="mt-2">Loading filings...</p>
    </div>
  );
}

export default Loading;