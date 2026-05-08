/**
 * UI 狀態 store（純前端，不關 backend）。
 *
 * Scope 嚴格：T3.2 只放 activeTab 與 sidebar toggle。新增前先想「這該不該
 * 進元件 local state？」——store 只放跨元件共用的 UI 狀態。
 */
import { create } from "zustand";

interface UIState {
  /** 當前 active pond tab 顯示名（與 Header tabs 對齊） */
  activeTab: string | null;
  /** Sidebar 摺疊（T3.3 layout 才會接，目前 placeholder） */
  isSidebarOpen: boolean;
  setActiveTab: (name: string | null) => void;
  toggleSidebar: () => void;
}

export const useUIStore = create<UIState>((set) => ({
  activeTab: null,
  isSidebarOpen: true,
  setActiveTab: (name) => {
    set({ activeTab: name });
  },
  toggleSidebar: () => {
    set((s) => ({ isSidebarOpen: !s.isSidebarOpen }));
  },
}));
