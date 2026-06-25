import { LogOut } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { Button } from "../../../shared/ui/Button";
import { useLogoutMutation } from "../hooks";

export function LogoutButton() {
  const navigate = useNavigate();
  const logoutMutation = useLogoutMutation();

  function handleLogout() {
    logoutMutation.mutate(undefined, {
      onSettled: () => {
        navigate("/login", { replace: true });
      }
    });
  }

  return (
    <Button
      icon={<LogOut size={18} />}
      isLoading={logoutMutation.isPending}
      onClick={handleLogout}
      variant="ghost"
    >
      Logout
    </Button>
  );
}
