import { Button } from "@/components/ui/Button";
import CustomButton from "@/components/CustomButton";
import { footer } from "@/lib/format";

export default function Player() {
  return <main><Button>Player</Button><CustomButton>{footer}</CustomButton></main>;
}
