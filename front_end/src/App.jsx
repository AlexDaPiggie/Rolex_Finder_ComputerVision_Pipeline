import { useEffect, useState } from "react";
import NavBar from "./components/UI/NavBar";
import Home from "./pages/Home";
import Authors from "./pages/Authors";
import HowItWorks from "./pages/HowItWorks";
import { rolexHealth } from "./api/client";

function App() {
  const [page, setPage] = useState("home");
  // "warming" until the backend answers the health ping, then "ready"
  const [serverState, setServerState] = useState("warming");

  useEffect(() => {
    // Ping backend on page load to wake / warm the container
    rolexHealth().then((ready) => setServerState(ready ? "ready" : "warming"));
  }, []);

  return (
    <>
      <NavBar currentPage={page} onPageChange={setPage} />
      {page === "home" && <Home serverState={serverState} />}
      {page === "how" && <HowItWorks />}
      {page === "authors" && <Authors />}
    </>
  );
}

export default App;
