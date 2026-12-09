"""HTTP API for creating, continuing, and revising bedtime stories."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agent.agent import build_story_graph, open_checkpointer
from helper import (
    APIError,
    ContinueStoryRequest,
    ContinueStoryResponse,
    CreateStoryRequest,
    ReviseStoryRequest,
    ReviseStoryResponse,
    StoryResponse,
    continue_saved_story,
    revise_saved_story,
    start_saved_story,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Keep one SQLite checkpointer open for the life of the process."""
    checkpointer = open_checkpointer()
    try:
        app.state.story_graph = build_story_graph(checkpointer)
        yield
    finally:
        checkpointer.conn.close()


app = FastAPI(title="Kanaali Tales", lifespan=lifespan)

# The browser calls this API directly, so preflight OPTIONS must succeed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(APIError)
async def handle_api_error(_request: Request, exc: APIError) -> JSONResponse:
    """Return `{error, message}` instead of FastAPI's default detail wrapper."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.error, "message": exc.message},
    )


@app.post("/stories", response_model=StoryResponse)
def create_story(body: CreateStoryRequest, request: Request) -> StoryResponse:
    """Create a complete story, or the opening of an interactive story."""
    return start_saved_story(request.app.state.story_graph, body)


@app.post("/stories/{story_id}/continue", response_model=ContinueStoryResponse)
def continue_story(
    story_id: str, body: ContinueStoryRequest, request: Request
) -> ContinueStoryResponse:
    """Append the next part of an interactive story for the chosen option."""
    return continue_saved_story(request.app.state.story_graph, story_id, body)


@app.post("/stories/{story_id}/revise", response_model=ReviseStoryResponse)
def revise_story(
    story_id: str, body: ReviseStoryRequest, request: Request
) -> ReviseStoryResponse:
    """Revise a complete or interactive story and return the full text."""
    return revise_saved_story(request.app.state.story_graph, story_id, body)
