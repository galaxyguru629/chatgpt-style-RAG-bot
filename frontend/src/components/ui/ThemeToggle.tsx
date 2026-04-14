import * as Switch from "@radix-ui/react-switch";
import { motion } from "framer-motion";
import { useAppDispatch, useAppSelector } from "../../hooks/redux";
import { toggleTheme } from "../../features/ui/uiSlice";

export const ThemeToggle = () => {
  const theme = useAppSelector((state) => state.ui.theme);
  const dispatch = useAppDispatch();

  return (
    <div className="inline-flex items-center gap-2 rounded-lg border border-border bg-bg px-2 py-1 text-[11px] text-muted">
      <span className="tabular-nums">{theme === "dark" ? "Dark" : "Light"}</span>
      <Switch.Root
        checked={theme === "dark"}
        onCheckedChange={() => dispatch(toggleTheme())}
        className="relative h-5 w-9 rounded-full bg-muted/30 outline-none transition data-[state=checked]:bg-accent"
        aria-label="Toggle color theme"
      >
        <Switch.Thumb asChild>
          <motion.span
            layout
            transition={{ type: "spring", damping: 20, stiffness: 300 }}
            className="block h-4 w-4 translate-x-0.5 rounded-full bg-white shadow data-[state=checked]:translate-x-4"
          />
        </Switch.Thumb>
      </Switch.Root>
    </div>
  );
};
