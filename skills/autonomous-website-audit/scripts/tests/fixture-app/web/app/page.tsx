import { Button } from "@/components/ui/Button";
import { footer, formatScore, total } from "@/lib/format";

export default function Home() {
  return <main><Button>{formatScore(total)}</Button><p>{footer}</p></main>;
}
