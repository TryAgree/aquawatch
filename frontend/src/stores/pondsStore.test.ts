import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "@/api/client";
import * as pondsApi from "@/api/ponds";
import { usePondsStore } from "@/stores/pondsStore";
import type { PondRead } from "@/types/api";

const FAKE_POND: PondRead = {
  id: 1,
  user_id: 1,
  name: "A 池",
  species: "white_shrimp",
  volume_m3: 100,
  stocked_at: "2026-03-01",
  stocking_density: 50,
  status: "active",
  created_at: "2026-03-01T00:00:00+00:00",
};

describe("pondsStore", () => {
  beforeEach(() => {
    // reset store
    usePondsStore.setState({
      ponds: [],
      activePondId: null,
      isLoading: false,
      error: null,
    });
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("loadPonds fetches and sets ponds when empty", async () => {
    vi.spyOn(pondsApi, "listPonds").mockResolvedValue([FAKE_POND]);

    await usePondsStore.getState().loadPonds();

    expect(usePondsStore.getState().ponds).toHaveLength(1);
    expect(usePondsStore.getState().ponds[0]?.name).toBe("A 池");
    expect(usePondsStore.getState().isLoading).toBe(false);
  });

  it("loadPonds is no-op when ponds already loaded", async () => {
    usePondsStore.setState({ ponds: [FAKE_POND] });
    const spy = vi.spyOn(pondsApi, "listPonds").mockResolvedValue([]);

    await usePondsStore.getState().loadPonds();

    expect(spy).not.toHaveBeenCalled();
  });

  it("refreshPonds always re-fetches even if ponds present", async () => {
    usePondsStore.setState({ ponds: [FAKE_POND] });
    const spy = vi.spyOn(pondsApi, "listPonds").mockResolvedValue([]);

    await usePondsStore.getState().refreshPonds();

    expect(spy).toHaveBeenCalledOnce();
    expect(usePondsStore.getState().ponds).toEqual([]);
  });

  it("captures ApiError on fetch failure", async () => {
    const apiErr = new ApiError("HTTP_500", "boom", 500);
    vi.spyOn(pondsApi, "listPonds").mockRejectedValue(apiErr);

    await usePondsStore.getState().refreshPonds();

    const state = usePondsStore.getState();
    expect(state.error).toBeInstanceOf(ApiError);
    expect(state.error?.code).toBe("HTTP_500");
    expect(state.isLoading).toBe(false);
  });

  it("selectPond updates activePondId; clearError resets error", () => {
    usePondsStore.getState().selectPond(7);
    expect(usePondsStore.getState().activePondId).toBe(7);

    usePondsStore.setState({ error: new ApiError("X", "msg", 500) });
    usePondsStore.getState().clearError();
    expect(usePondsStore.getState().error).toBeNull();
  });
});
