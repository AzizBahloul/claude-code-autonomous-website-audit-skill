import { useSession } from "../../../lib/session";
export default function Admin() {
  const user = useSession();
  if (user.role !== "admin") return <main>Access denied</main>;
  return <main>Admin</main>;
}
