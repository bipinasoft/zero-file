import { Layout, RequireLogin, useAuth } from "./components/Layout";
import Assistant from "./pages/Assistant";
import CaHelp from "./pages/CaHelp";
import Dashboard from "./pages/Dashboard";
import FilingDetail from "./pages/FilingDetail";
import Login from "./pages/Login";
import NilCheck from "./pages/NilCheck";
import Staff from "./pages/Staff";
import { STAFF_ROLES } from "./lib/api";
import { match, useRoute } from "./lib/router";

// The marketing landing page lives in the separate /landing-page folder.
// App home: guests start with the Nil Check, customers see their filings, staff see the console.
function Home() {
  const user = useAuth();
  if (!user) return <NilCheck />;
  return STAFF_ROLES.includes(user.role) ? <Staff /> : <Dashboard />;
}

export default function App() {
  const path = useRoute();
  let page;
  let params: Record<string, string> | null;
  if (path === "/") page = <Home />;
  else if (path === "/check") page = <NilCheck />;
  else if (path === "/login") page = <Login />;
  else if (path === "/assistant") page = <Assistant />;
  else if (path === "/ca") page = <RequireLogin><CaHelp /></RequireLogin>;
  else if (path === "/dashboard") page = <RequireLogin><Dashboard /></RequireLogin>;
  else if ((params = match("/filing/:id", path))) page = <RequireLogin><FilingDetail id={params.id} /></RequireLogin>;
  else if (path === "/staff") page = <RequireLogin><Staff /></RequireLogin>;
  else page = <div className="container page"><div className="card empty"><h2>Page not found</h2></div></div>;
  return <Layout path={path}>{page}</Layout>;
}
