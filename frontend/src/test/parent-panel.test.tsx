import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ParentPanel } from "@/components/story/ParentPanel";

describe("ParentPanel evaluation scale", () => {
  it("shows each evaluation score out of 5 and sizes its bar accordingly", () => {
    render(<ParentPanel evaluation={{ safety: 4 }} version={1} />);

    fireEvent.click(screen.getByRole("button", { name: "Parent's corner" }));

    expect(screen.getByText("4/5")).toBeInTheDocument();
    expect(screen.queryByText("4/10")).not.toBeInTheDocument();
    expect(
      screen.getByText("4/5").parentElement?.nextElementSibling?.firstElementChild,
    ).toHaveStyle({ width: "80%" });
  });
});
