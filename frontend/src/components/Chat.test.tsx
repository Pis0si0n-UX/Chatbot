import { afterEach, expect, test } from "vitest";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Chat from "./Chat";

afterEach(cleanup);

function messageTexts() {
  return within(screen.getByRole("list"))
    .getAllByRole("listitem")
    .map((item) => item.textContent);
}

test("shows the empty state before the first message", () => {
  render(<Chat />);
  expect(screen.getByText("No messages yet.")).toBeDefined();
  expect(screen.queryByRole("list")).toBeNull();
});

test("clicking Send adds the trimmed message and clears the input", async () => {
  const user = userEvent.setup();
  render(<Chat />);
  const input = screen.getByRole<HTMLInputElement>("textbox", {
    name: "Message",
  });

  await user.type(input, "  hello  ");
  await user.click(screen.getByRole("button", { name: "Send" }));

  expect(messageTexts()).toEqual(["hello"]);
  expect(input.value).toBe("");
  expect(screen.queryByText("No messages yet.")).toBeNull();
});

test("pressing Enter sends, and messages stay in the order sent", async () => {
  const user = userEvent.setup();
  render(<Chat />);
  const input = screen.getByRole<HTMLInputElement>("textbox", {
    name: "Message",
  });

  await user.type(input, "hello{Enter}");
  await user.type(input, "second{Enter}");

  expect(messageTexts()).toEqual(["hello", "second"]);
  expect(input.value).toBe("");
});

test("whitespace-only input adds nothing", async () => {
  const user = userEvent.setup();
  render(<Chat />);
  const input = screen.getByRole("textbox", { name: "Message" });
  const send = screen.getByRole("button", { name: "Send" });

  await user.type(input, "   ");
  await user.click(send);
  expect(screen.getByText("No messages yet.")).toBeDefined();
  expect(screen.queryByRole("list")).toBeNull();

  await user.clear(input);
  await user.type(input, "hello{Enter}");
  await user.type(input, "   ");
  await user.click(send);
  expect(messageTexts()).toEqual(["hello"]);
});

test("shows HTML in a message as literal text", async () => {
  const user = userEvent.setup();
  render(<Chat />);

  await user.type(screen.getByRole("textbox", { name: "Message" }), "<b>hi</b>");
  await user.click(screen.getByRole("button", { name: "Send" }));

  const list = screen.getByRole("list");
  expect(messageTexts()).toEqual(["<b>hi</b>"]);
  expect(list.querySelector("b")).toBeNull();
});
