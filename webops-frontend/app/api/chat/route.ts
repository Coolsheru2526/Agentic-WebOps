import { NextRequest, NextResponse } from "next/server";
import { getServerSession } from "next-auth";
import { authOptions } from "../../auth-options";

const BACKEND_URL = process.env.BACKEND_URL!; // e.g. http://localhost:8000

export async function POST(req: NextRequest) {
  const session = await getServerSession(authOptions);
  if (!session) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { conversationId, message } = await req.json();

  try {
    const res = await fetch(`${BACKEND_URL}/process`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_input: message }),
    });

    if (!res.ok) {
      const err = await res.text();
      console.error("Backend error:", err);
      return NextResponse.json(
        { error: "Backend error", detail: err },
        { status: 500 }
      );
    }

    const data = await res.json();

    return NextResponse.json({
      reply: data.result ?? "No summary available",
      requestId: data.request_id,
    });
  } catch (e) {
    console.error("Error calling backend /process:", e);
    return NextResponse.json(
      { error: "Failed to reach backend" },
      { status: 500 }
    );
  }
}
