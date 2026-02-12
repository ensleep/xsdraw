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

import { convertToExcalidrawElements } from "@excalidraw/excalidraw";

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

  // 处理消息
  const handleMessage = useCallback(
    async (data: any) => {
      switch (data.type) {
        case "init":
        case "scene_update":
          isRemoteUpdateRef.current = true;

          if (data.elements && excalidrawAPI) {
            excalidrawAPI.updateScene({ elements: data.elements });
            lastSyncedRef.current = JSON.stringify(data.elements);
            onRemoteUpdateRef.current?.(data.source || "unknown");
          }

          setTimeout(() => {
            isRemoteUpdateRef.current = false;
          }, 100);
          break;

        case "scene_clear":
          isRemoteUpdateRef.current = true;
          if (excalidrawAPI) {
            excalidrawAPI.updateScene({ elements: [] });
            lastSyncedRef.current = "[]";
          }
          setTimeout(() => {
            isRemoteUpdateRef.current = false;
          }, 100);
          break;

        case "mermaid_parse":
          if (data.definition && mermaidLib && excalidrawAPI) {
            try {
              const result = await mermaidLib.parseMermaidToExcalidraw(
                data.definition,
              );
              const elements = convertToExcalidrawElements(result.elements, {
                regenerateIds: true,
              });

              const currentElements = data.clearExisting
                ? []
                : excalidrawAPI.getSceneElements();

              const newElements = [...currentElements, ...elements];

              isRemoteUpdateRef.current = true;
              excalidrawAPI.updateScene({ elements: newElements });
              lastSyncedRef.current = JSON.stringify(newElements);

              excalidrawAPI.scrollToContent(elements, {
                fitToContent: true,
              });

              setTimeout(() => {
                isRemoteUpdateRef.current = false;
              }, 100);
            } catch {
              // Mermaid 解析失败
            }
          }
          break;

        case "pong":
          break;
      }
    },
    [excalidrawAPI, mermaidLib],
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

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          handleMessage(data);
        } catch {
          // 消息解析失败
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
