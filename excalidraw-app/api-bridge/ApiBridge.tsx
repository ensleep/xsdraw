/**
 * XSDraw WebSocket Bridge - 双向同步版
 *
 * 功能：
 * 1. 前端修改 → 同步到后端
 * 2. 后端修改 → 同步到前端
 * 3. 完整状态同步（元素 + 视图状态）
 * 4. Mermaid 解析支持
 *
 * Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
 */

import { useEffect, useRef, useCallback, useState } from "react";

import {
  convertToExcalidrawElements,
  exportToBlob,
} from "@excalidraw/excalidraw";

export interface ApiBridgeProps {
  excalidrawAPI: any;
  wsUrl?: string;
  enabled?: boolean;
  onConnect?: () => void;
  onDisconnect?: () => void;
  onError?: (error: Error) => void;
  onRemoteUpdate?: (source: string) => void;
}

export const ApiBridge: React.FC<ApiBridgeProps> = ({
  excalidrawAPI,
  wsUrl = "ws://localhost:8555/ws",
  enabled = true,
  onConnect,
  onDisconnect,
  onError,
  onRemoteUpdate,
}) => {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const isRemoteUpdateRef = useRef(false);
  const lastSyncedRef = useRef<string>("");
  const [mermaidLib, setMermaidLib] = useState<any>(null);
  const onRemoteUpdateRef = useRef(onRemoteUpdate);

  // 保持 ref 更新
  useEffect(() => {
    onRemoteUpdateRef.current = onRemoteUpdate;
  }, [onRemoteUpdate]);

  // 加载 Mermaid 库
  useEffect(() => {
    import("@excalidraw/mermaid-to-excalidraw")
      .then((lib) => {
        setMermaidLib(lib);
      })
      .catch(() => {
        // Mermaid 库加载失败，功能降级
      });
  }, []);

  // 同步到后端
  const syncToBackend = useCallback(
    (elements: any[]) => {
      if (isRemoteUpdateRef.current) {
        return;
      }

      const current = JSON.stringify(elements);
      if (current === lastSyncedRef.current) {
        return;
      }

      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: "local_update",
            elements,
            timestamp: Date.now(),
          }),
        );
        lastSyncedRef.current = current;
      }
    },
    [], // eslint-disable-line react-hooks/exhaustive-deps
  );

  // 同步画布状态到后端（供远程更新后调用）
  const syncCanvasToBackend = useCallback(() => {
    if (!excalidrawAPI || wsRef.current?.readyState !== WebSocket.OPEN) {
      return;
    }
    const elements = excalidrawAPI.getSceneElements();
    wsRef.current.send(
      JSON.stringify({
        type: "canvas_data",
        requestId: "auto",
        elements: elements.map((el: any) => ({
          id: el.id,
          type: el.type,
          x: el.x,
          y: el.y,
          width: el.width,
          height: el.height,
          text: el.text || el.originalText,
          strokeColor: el.strokeColor,
          backgroundColor: el.backgroundColor,
          startBinding: el.startBinding,
          endBinding: el.endBinding,
        })),
        timestamp: Date.now(),
      }),
    );
  }, [excalidrawAPI]);

  // 辅助：应用远程更新到画布
  const applyRemoteElements = useCallback(
    (
      newElements: readonly any[],
      clearExisting: boolean,
      scrollTo: boolean = true,
    ) => {
      if (!excalidrawAPI) {
        return;
      }

      const currentElements = clearExisting
        ? []
        : excalidrawAPI.getSceneElements();

      const allElements = [...currentElements, ...newElements];

      isRemoteUpdateRef.current = true;
      excalidrawAPI.updateScene({ elements: allElements });
      lastSyncedRef.current = JSON.stringify(allElements);
      onRemoteUpdateRef.current?.("api");

      if (scrollTo && newElements.length > 0) {
        excalidrawAPI.scrollToContent(newElements, {
          fitToContent: true,
        });
      }

      // 远程更新后，将最新画布状态同步回后端
      setTimeout(() => {
        isRemoteUpdateRef.current = false;
        syncCanvasToBackend();
      }, 300);
    },
    [excalidrawAPI, syncCanvasToBackend],
  );

  // 处理消息
  const handleMessage = useCallback(
    async (data: any) => {
      switch (data.type) {
        case "init":
          // 初始化场景
          isRemoteUpdateRef.current = true;
          if (data.elements && excalidrawAPI) {
            excalidrawAPI.updateScene({ elements: data.elements });
            lastSyncedRef.current = JSON.stringify(data.elements);
            onRemoteUpdateRef.current?.(data.source || "unknown");
          }
          setTimeout(() => {
            isRemoteUpdateRef.current = false;
          }, 200);
          break;

        case "scene_update":
          // 直接设置完整元素（支持 clearExisting）
          isRemoteUpdateRef.current = true;
          if (data.elements && excalidrawAPI) {
            const currentElements = data.clearExisting
              ? []
              : excalidrawAPI.getSceneElements();
            const allElements = [...currentElements, ...data.elements];

            excalidrawAPI.updateScene({ elements: allElements });
            lastSyncedRef.current = JSON.stringify(allElements);
            onRemoteUpdateRef.current?.(data.source || "unknown");

            // 自动聚焦到新元素
            if (data.elements.length > 0) {
              excalidrawAPI.scrollToContent(data.elements, {
                fitToContent: true,
              });
            }
          }
          setTimeout(() => {
            isRemoteUpdateRef.current = false;
          }, 200);
          break;

        case "scene_update_skeleton":
          // skeleton 格式：使用 convertToExcalidrawElements 转换
          if (data.elements && excalidrawAPI) {
            try {
              const elements = convertToExcalidrawElements(data.elements, {
                regenerateIds: false,
              });
              applyRemoteElements(elements, data.clearExisting ?? true, true);
            } catch (e) {
              // eslint-disable-next-line no-console
              console.error("[ApiBridge] skeleton 转换失败:", e);
            }
          }
          break;

        case "scene_clear":
          isRemoteUpdateRef.current = true;
          if (excalidrawAPI) {
            excalidrawAPI.updateScene({ elements: [] });
            lastSyncedRef.current = "[]";
          }
          setTimeout(() => {
            isRemoteUpdateRef.current = false;
          }, 200);
          break;

        case "mermaid_parse":
        case "mermaid_create":
          // eslint-disable-next-line no-console
          console.log("[ApiBridge] 收到 Mermaid 请求:", data.type);
          if (data.definition && mermaidLib && excalidrawAPI) {
            try {
              // eslint-disable-next-line no-console
              console.log("[ApiBridge] 解析 Mermaid:", data.definition);
              const result = await mermaidLib.parseMermaidToExcalidraw(
                data.definition,
              );
              // eslint-disable-next-line no-console
              console.log(
                "[ApiBridge] Mermaid 解析结果:",
                result.elements?.length,
                "个元素",
              );
              const elements = convertToExcalidrawElements(result.elements, {
                regenerateIds: true,
              });
              applyRemoteElements(elements, data.clearExisting ?? true, true);
            } catch (e) {
              // eslint-disable-next-line no-console
              console.error("[ApiBridge] Mermaid 解析失败:", e);
            }
          } else {
            // eslint-disable-next-line no-console
            console.warn("[ApiBridge] Mermaid 缺少依赖:", {
              definition: !!data.definition,
              mermaidLib: !!mermaidLib,
              excalidrawAPI: !!excalidrawAPI,
            });
          }
          break;

        case "pong":
          break;

        case "get_canvas":
          // 后端请求获取画布数据
          if (excalidrawAPI && wsRef.current?.readyState === WebSocket.OPEN) {
            const elements = excalidrawAPI.getSceneElements();
            wsRef.current.send(
              JSON.stringify({
                type: "canvas_data",
                requestId: data.requestId,
                elements: elements.map((el: any) => ({
                  id: el.id,
                  type: el.type,
                  x: el.x,
                  y: el.y,
                  width: el.width,
                  height: el.height,
                  // 文本内容
                  text: el.text || el.originalText,
                  // 样式
                  strokeColor: el.strokeColor,
                  backgroundColor: el.backgroundColor,
                  // 箭头连接
                  startBinding: el.startBinding,
                  endBinding: el.endBinding,
                })),
                timestamp: Date.now(),
              }),
            );
          }
          break;

        case "update_elements":
          // 更新指定元素
          if (data.updates && excalidrawAPI) {
            isRemoteUpdateRef.current = true;
            const currentElements = excalidrawAPI.getSceneElements();
            const updatedElements = currentElements.map((el: any) => {
              const update = data.updates.find((u: any) => u.id === el.id);
              if (update) {
                return { ...el, ...update.changes };
              }
              return el;
            });
            excalidrawAPI.updateScene({ elements: updatedElements });
            lastSyncedRef.current = JSON.stringify(updatedElements);
            onRemoteUpdateRef.current?.("api");
            setTimeout(() => {
              isRemoteUpdateRef.current = false;
              syncCanvasToBackend();
            }, 300);
          }
          break;

        case "delete_elements":
          // 删除指定元素
          if (data.ids && excalidrawAPI) {
            isRemoteUpdateRef.current = true;
            const currentElements = excalidrawAPI.getSceneElements();
            const idsToDelete = new Set(data.ids);
            const remainingElements = currentElements.filter(
              (el: any) => !idsToDelete.has(el.id),
            );
            excalidrawAPI.updateScene({ elements: remainingElements });
            lastSyncedRef.current = JSON.stringify(remainingElements);
            onRemoteUpdateRef.current?.("api");
            setTimeout(() => {
              isRemoteUpdateRef.current = false;
              syncCanvasToBackend();
            }, 300);
          }
          break;

        case "add_elements":
          // 追加元素（不清空画布）
          if (data.elements && excalidrawAPI) {
            try {
              const newElements = data.skeleton
                ? convertToExcalidrawElements(data.elements, {
                    regenerateIds: false,
                  })
                : data.elements;
              applyRemoteElements(newElements, false, data.scrollTo ?? true);
            } catch (e) {
              // eslint-disable-next-line no-console
              console.error("[ApiBridge] 添加元素失败:", e);
            }
          }
          break;

        case "export_image":
          // 导出画布为图片
          // eslint-disable-next-line no-console
          console.log("[ApiBridge] 收到导出图片请求:", data.requestId);
          if (excalidrawAPI) {
            try {
              const elements = excalidrawAPI.getSceneElements();
              const appState = excalidrawAPI.getAppState();
              const files = excalidrawAPI.getFiles();
              // eslint-disable-next-line no-console
              console.log("[ApiBridge] 准备导出:", elements.length, "个元素");

              if (elements.length === 0) {
                // 画布为空
                wsRef.current?.send(
                  JSON.stringify({
                    type: "export_image_result",
                    requestId: data.requestId,
                    success: false,
                    error: "画布为空，没有可导出的内容",
                  }),
                );
                break;
              }

              const format = data.format || "png";
              const mimeType =
                format === "jpg" || format === "jpeg"
                  ? "image/jpeg"
                  : "image/png";

              // eslint-disable-next-line no-console
              console.log("[ApiBridge] 开始导出 blob...", mimeType);
              const blob = await exportToBlob({
                elements,
                appState: {
                  ...appState,
                  exportWithDarkMode: data.darkMode ?? false,
                  exportBackground: data.background ?? true,
                },
                files,
                mimeType,
                quality: data.quality ?? 0.92,
              });
              // eslint-disable-next-line no-console
              console.log("[ApiBridge] blob 导出成功:", blob.size, "bytes");

              // 转换为 base64
              const reader = new FileReader();
              reader.onloadend = () => {
                const base64 = reader.result as string;
                // eslint-disable-next-line no-console
                console.log(
                  "[ApiBridge] base64 转换完成，发送结果...",
                  base64.length,
                );
                wsRef.current?.send(
                  JSON.stringify({
                    type: "export_image_result",
                    requestId: data.requestId,
                    success: true,
                    format,
                    mimeType,
                    base64,
                    size: blob.size,
                    elementCount: elements.length,
                  }),
                );
              };
              reader.onerror = () => {
                wsRef.current?.send(
                  JSON.stringify({
                    type: "export_image_result",
                    requestId: data.requestId,
                    success: false,
                    error: "图片编码失败",
                  }),
                );
              };
              reader.readAsDataURL(blob);
            } catch (e) {
              // eslint-disable-next-line no-console
              console.error("[ApiBridge] 导出图片失败:", e);
              wsRef.current?.send(
                JSON.stringify({
                  type: "export_image_result",
                  requestId: data.requestId,
                  success: false,
                  error: e instanceof Error ? e.message : "导出失败",
                }),
              );
            }
          }
          break;
      }
    },
    [excalidrawAPI, mermaidLib, applyRemoteElements, syncCanvasToBackend],
  );

  // 连接 WebSocket
  const connect = useCallback(() => {
    if (!enabled || !excalidrawAPI) {
      return;
    }

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        reconnectAttemptsRef.current = 0;
        onConnect?.();
      };

      ws.onmessage = async (event) => {
        try {
          const data = JSON.parse(event.data);
          await handleMessage(data);
        } catch (e) {
          // eslint-disable-next-line no-console
          console.error("[ApiBridge] 消息处理失败:", e);
        }
      };

      ws.onclose = () => {
        onDisconnect?.();

        const maxAttempts = 10;
        const delay = Math.min(
          1000 * Math.pow(2, reconnectAttemptsRef.current),
          30000,
        );

        if (reconnectAttemptsRef.current < maxAttempts) {
          reconnectTimeoutRef.current = setTimeout(() => {
            reconnectAttemptsRef.current++;
            connect();
          }, delay);
        }
      };

      ws.onerror = () => {
        onError?.(new Error("WebSocket error"));
      };
    } catch (error) {
      onError?.(error as Error);
    }
  }, [
    enabled,
    excalidrawAPI,
    wsUrl,
    onConnect,
    onDisconnect,
    onError,
    handleMessage,
  ]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  }, []);

  // 监听前端变化
  useEffect(() => {
    if (!enabled || !excalidrawAPI) {
      return;
    }

    const unsubscribe = excalidrawAPI.onChange((elements: any[]) => {
      syncToBackend(elements);
    });

    return () => {
      if (unsubscribe) {
        unsubscribe();
      }
    };
  }, [excalidrawAPI, enabled, syncToBackend]);

  // 初始化连接
  useEffect(() => {
    if (enabled && excalidrawAPI) {
      connect();
    }
    return () => disconnect();
  }, [enabled, excalidrawAPI, connect, disconnect]);

  // 心跳
  useEffect(() => {
    if (!enabled) {
      return;
    }

    const interval = setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: "ping" }));
      }
    }, 30000);

    return () => clearInterval(interval);
  }, [enabled]);

  return null;
};

export default ApiBridge;
