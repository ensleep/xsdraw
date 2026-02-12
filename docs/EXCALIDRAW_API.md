# Excalidraw (xsdraw) 公开 API 详解

> 本文档整理了 xsdraw 项目中所有可调用的 API，用于编程方式操作画布内容。

---

## 目录

1. [组件 Props API](#1-组件-props-api)
2. [Ref API (ExcalidrawImperativeAPI)](#2-ref-api-excalidrawimperativeapi)
3. [导出 API](#3-导出-api)
4. [元素创建和操作 API](#4-元素创建和操作-api)
5. [数据恢复 API](#5-数据恢复-api)
6. [文件加载 API](#6-文件加载-api)
7. [序列化 API](#7-序列化-api)
8. [库操作 API](#8-库操作-api)
9. [Action 注册 API](#9-action-注册-api)
10. [主要类型定义](#10-主要类型定义)
11. [使用示例](#11-使用示例)

---

## 1. 组件 Props API

### ExcalidrawProps 接口

```typescript
export interface ExcalidrawProps {
  // 数据回调
  onChange?: (
    elements: readonly OrderedExcalidrawElement[],
    appState: AppState,
    files: BinaryFiles,
  ) => void;

  onIncrement?: (event: DurableIncrement | EphemeralIncrement) => void;

  // 初始化数据
  initialData?: MaybePromise<ExcalidrawInitialDataState | null>;

  // API 回调（获取 ref API）
  excalidrawAPI?: (api: ExcalidrawImperativeAPI) => void;

  // 协作相关
  isCollaborating?: boolean;
  onPointerUpdate?: (payload: {
    pointer: { x: number; y: number; tool: "pointer" | "laser" };
    button: "down" | "up";
    pointersMap: Gesture["pointers"];
  }) => void;

  // UI 渲染
  renderTopLeftUI?: (
    isMobile: boolean,
    appState: UIAppState,
  ) => JSX.Element | null;
  renderTopRightUI?: (
    isMobile: boolean,
    appState: UIAppState,
  ) => JSX.Element | null;
  renderCustomStats?: (
    elements: readonly NonDeletedExcalidrawElement[],
    appState: UIAppState,
  ) => JSX.Element;
  renderEmbeddable?: (
    element: NonDeleted<ExcalidrawEmbeddableElement>,
    appState: AppState,
  ) => JSX.Element | null;

  // 模式设置
  viewModeEnabled?: boolean;
  zenModeEnabled?: boolean;
  gridModeEnabled?: boolean;
  objectsSnapModeEnabled?: boolean;

  // 主题和语言
  langCode?: Language["code"];
  theme?: Theme;
  name?: string;

  // UI 选项
  UIOptions?: Partial<UIOptions>;
  detectScroll?: boolean;
  handleKeyboardGlobally?: boolean;
  autoFocus?: boolean;

  // 文件和库
  libraryReturnUrl?: string;
  onLibraryChange?: (libraryItems: LibraryItems) => void | Promise<any>;
  generateIdForFile?: (file: File) => string | Promise<string>;

  // 链接处理
  generateLinkForSelection?: (id: string, type: "element" | "group") => string;
  onLinkOpen?: (
    element: NonDeletedExcalidrawElement,
    event: CustomEvent,
  ) => void;

  // 事件回调
  onPaste?: (
    data: ClipboardData,
    event: ClipboardEvent | null,
  ) => Promise<boolean> | boolean;
  onDuplicate?: (
    nextElements: readonly ExcalidrawElement[],
    prevElements: readonly ExcalidrawElement[],
  ) => ExcalidrawElement[] | void;
  onPointerDown?: (
    activeTool: AppState["activeTool"],
    pointerDownState: PointerDownState,
  ) => void;
  onPointerUp?: (
    activeTool: AppState["activeTool"],
    pointerDownState: PointerDownState,
  ) => void;
  onScrollChange?: (scrollX: number, scrollY: number, zoom: Zoom) => void;
  onUserFollow?: (payload: OnUserFollowedPayload) => void;

  // 其他
  validateEmbeddable?:
    | boolean
    | string[]
    | RegExp
    | RegExp[]
    | ((link: string) => boolean | undefined);
  aiEnabled?: boolean;
  showDeprecatedFonts?: boolean;
  renderScrollbars?: boolean;
  children?: React.ReactNode;
}
```

---

## 2. Ref API (ExcalidrawImperativeAPI)

这是通过 `excalidrawAPI` prop 获取的核心编程接口：

```typescript
export interface ExcalidrawImperativeAPI {
  // ========== 场景操作 ==========

  /**
   * 更新场景数据（元素和状态）
   */
  updateScene: (sceneData: {
    elements?: SceneData["elements"];
    appState?: Partial<AppState>;
  }) => void;

  /**
   * 应用增量变更
   */
  applyDeltas: (deltas: any[]) => void;

  /**
   * 修改单个元素
   */
  mutateElement: (
    element: ExcalidrawElement,
    updates: Partial<ExcalidrawElement>,
  ) => void;

  /**
   * 重置场景
   */
  resetScene: () => void;

  // ========== 获取场景数据 ==========

  /**
   * 获取所有元素（包括已删除的）
   */
  getSceneElementsIncludingDeleted: () => OrderedExcalidrawElement[];

  /**
   * 获取元素 Map（包括已删除的）
   */
  getSceneElementsMapIncludingDeleted: () => Map<string, ExcalidrawElement>;

  /**
   * 获取当前场景元素
   */
  getSceneElements: () => NonDeletedExcalidrawElement[];

  /**
   * 获取应用状态
   */
  getAppState: () => AppState;

  /**
   * 获取文件数据
   */
  getFiles: () => BinaryFiles;

  /**
   * 获取场景名称
   */
  getName: () => string | null;

  // ========== 视图控制 ==========

  /**
   * 滚动到指定内容
   */
  scrollToContent: (
    target: ExcalidrawElement | ExcalidrawElement[] | string,
    opts?: {
      fitToContent?: boolean;
      animate?: boolean;
      duration?: number;
      canvasOffsets?: Offsets;
    },
  ) => void;

  // ========== 历史操作 ==========

  history: {
    clear: () => void;
  };

  // ========== 工具和光标 ==========

  /**
   * 设置当前工具
   */
  setActiveTool: (
    tool: { type: ToolType } | { type: "custom"; customType: string },
  ) => void;

  /**
   * 设置光标样式
   */
  setCursor: (cursor: string) => void;

  /**
   * 重置光标
   */
  resetCursor: () => void;

  // ========== UI 控制 ==========

  /**
   * 切换侧边栏
   */
  toggleSidebar: (opts: {
    name: string;
    tab?: string;
    force?: boolean;
  }) => boolean;

  /**
   * 更新框架渲染
   */
  updateFrameRendering: (opts: {
    enabled?: boolean;
    name?: boolean;
    outline?: boolean;
    clip?: boolean;
  }) => void;

  // ========== 注册和刷新 ==========

  /**
   * 注册自定义 Action
   */
  registerAction: (action: Action) => void;

  /**
   * 刷新画布
   */
  refresh: () => void;

  /**
   * 显示 Toast 消息
   */
  setToast: (
    toast: { message: string; closable?: boolean; duration?: number } | null,
  ) => void;

  // ========== 文件操作 ==========

  /**
   * 添加文件
   */
  addFiles: (files: BinaryFileData[]) => void;

  // ========== 库操作 ==========

  /**
   * 更新库
   */
  updateLibrary: (opts: {
    libraryItems: LibraryItemsSource;
    merge?: boolean;
    prompt?: boolean;
    openLibraryMenu?: boolean;
    defaultStatus?: "unpublished" | "published";
  }) => Promise<LibraryItems>;

  // ========== 编辑器信息 ==========

  id: string;
  getEditorInterface: () => EditorInterface;

  // ========== 事件订阅 ==========

  onChange: (
    callback: (
      elements: readonly ExcalidrawElement[],
      appState: AppState,
      files: BinaryFiles,
    ) => void,
  ) => UnsubscribeCallback;

  onIncrement: (
    callback: (event: DurableIncrement | EphemeralIncrement) => void,
  ) => UnsubscribeCallback;

  onPointerDown: (
    callback: (
      activeTool: AppState["activeTool"],
      pointerDownState: PointerDownState,
      event: React.PointerEvent,
    ) => void,
  ) => UnsubscribeCallback;

  onPointerUp: (
    callback: (
      activeTool: AppState["activeTool"],
      pointerDownState: PointerDownState,
      event: PointerEvent,
    ) => void,
  ) => UnsubscribeCallback;

  onScrollChange: (
    callback: (scrollX: number, scrollY: number, zoom: Zoom) => void,
  ) => UnsubscribeCallback;

  onUserFollow: (
    callback: (payload: OnUserFollowedPayload) => void,
  ) => UnsubscribeCallback;
}
```

---

## 3. 导出 API

### 3.1 exportToCanvas

将画布元素导出为 HTML Canvas 元素。

```typescript
export const exportToCanvas = ({
  elements,           // 要导出的元素数组
  appState,           // 应用状态（可选）
  files,              // 二进制文件数据
  maxWidthOrHeight,   // 最大宽/高限制
  getDimensions,      // 自定义尺寸计算函数
  exportPadding,      // 导出边距
  exportingFrame,     // 是否导出帧
}): HTMLCanvasElement
```

**使用示例：**

```javascript
import { exportToCanvas } from "@excalidraw/excalidraw";

const canvas = exportToCanvas({
  elements: excalidrawAPI.getSceneElements(),
  appState: excalidrawAPI.getAppState(),
  files: excalidrawAPI.getFiles(),
});
document.body.appendChild(canvas);
```

### 3.2 exportToBlob

将画布元素导出为 Blob 对象。

```typescript
export const exportToBlob = async (
  opts: {
    elements: readonly NonDeleted<ExcalidrawElement>[];
    appState?: Partial<AppState>;
    files: BinaryFiles | null;
    maxWidthOrHeight?: number;
    exportingFrame?: ExcalidrawFrameLikeElement | null;
    getDimensions?: (width: number, height: number) => { width: number; height: number; scale?: number };
    mimeType?: string;    // 默认 "image/png"
    quality?: number;     // 0-1
    exportPadding?: number;
  }
): Promise<Blob>
```

**使用示例：**

```javascript
import { exportToBlob } from "@excalidraw/excalidraw";

const blob = await exportToBlob({
  elements: excalidrawAPI.getSceneElements(),
  appState: { exportBackground: true },
  files: excalidrawAPI.getFiles(),
  mimeType: "image/png",
});
const url = URL.createObjectURL(blob);
```

### 3.3 exportToSvg

将画布元素导出为 SVG 元素。

```typescript
export const exportToSvg = async ({
  elements,
  appState,
  files,
  exportPadding,
  renderEmbeddables,
  exportingFrame,
  skipInliningFonts,
  reuseImages,
}): Promise<SVGSVGElement>
```

**使用示例：**

```javascript
import { exportToSvg } from "@excalidraw/excalidraw";

const svg = await exportToSvg({
  elements: excalidrawAPI.getSceneElements(),
  appState: excalidrawAPI.getAppState(),
  files: excalidrawAPI.getFiles(),
});
document.body.appendChild(svg);
```

### 3.4 exportToClipboard

将画布元素导出到剪贴板。

```typescript
export const exportToClipboard = async (
  opts: {
    elements: readonly NonDeleted<ExcalidrawElement>[];
    appState?: Partial<AppState>;
    files: BinaryFiles | null;
    type: "png" | "svg" | "json";
    mimeType?: string;
    quality?: number;
  }
): Promise<void>
```

---

## 4. 元素创建和操作 API

### 4.1 convertToExcalidrawElements

将简化的元素骨架数据转换为完整的 Excalidraw 元素。

```typescript
export const convertToExcalidrawElements = (
  elementsSkeleton: ExcalidrawElementSkeleton[] | null,
  opts?: { regenerateIds: boolean },  // 默认 true
): ExcalidrawElement[]
```

**支持的元素类型：**

| 类型         | 描述     |
| ------------ | -------- |
| `rectangle`  | 矩形     |
| `ellipse`    | 椭圆     |
| `diamond`    | 菱形     |
| `arrow`      | 箭头     |
| `line`       | 线条     |
| `text`       | 文本     |
| `image`      | 图片     |
| `frame`      | 框架     |
| `magicframe` | 魔法框架 |

**使用示例：**

```javascript
import { convertToExcalidrawElements } from "@excalidraw/excalidraw";

const elements = convertToExcalidrawElements(
  [
    { type: "rectangle", x: 100, y: 100, width: 200, height: 100 },
    { type: "text", x: 150, y: 150, text: "Hello World" },
    {
      type: "arrow",
      x: 300,
      y: 150,
      width: 100,
      height: 50,
      start: { id: "rect-1" },
      end: { id: "rect-2" },
    },
  ],
  { regenerateIds: true },
);

// 添加到画布
excalidrawAPI.updateScene({
  elements: [...excalidrawAPI.getSceneElements(), ...elements],
});
```

### 4.2 newElement 系列

```typescript
// 创建基础元素
export const newElement = (opts: {
  type: "rectangle" | "ellipse" | "diamond";
} & ElementConstructorOpts): NonDeleted<ExcalidrawGenericElement>

// 创建文本元素
export const newTextElement = (opts: {
  text: string;
  fontSize?: number;
  fontFamily?: FontFamilyValues;
  textAlign?: TextAlign;
  verticalAlign?: VerticalAlign;
} & ElementConstructorOpts): NonDeleted<ExcalidrawTextElement>

// 创建线性元素
export const newLinearElement = (opts: {
  type: "line" | "arrow";
  points?: LocalPoint[];
} & ElementConstructorOpts): NonDeleted<ExcalidrawLinearElement>

// 创建箭头元素
export const newArrowElement = (opts: {
  type: "arrow";
  startArrowhead?: Arrowhead | null;
  endArrowhead?: Arrowhead | null;
  elbowed?: boolean;
} & ElementConstructorOpts): NonDeleted<ExcalidrawArrowElement>

// 创建图片元素
export const newImageElement = (opts: {
  type: "image";
  status?: "pending" | "saved" | "error";
  fileId?: FileId;
  scale?: [number, number];
  crop?: ImageCrop | null;
} & ElementConstructorOpts): NonDeleted<ExcalidrawImageElement>

// 创建框架元素
export const newFrameElement = (opts: {
  name?: string;
} & ElementConstructorOpts): NonDeleted<ExcalidrawFrameElement>
```

### 4.3 元素修改

```typescript
// 更新元素（直接修改）
export const mutateElement = <TElement extends Mutable<ExcalidrawElement>>(
  element: TElement,
  elementsMap: ElementsMap,
  updates: ElementUpdate<TElement>,
  options?: { isDragging?: boolean },
): TElement

// 创建更新后的元素副本（不可变）
export const newElementWith = <TElement extends ExcalidrawElement>(
  element: TElement,
  updates: ElementUpdate<TElement>,
  force?: boolean,
): TElement

// 版本号递增
export const bumpVersion = <T extends Mutable<ExcalidrawElement>>(
  element: T,
  version?: number,
): T
```

---

## 5. 数据恢复 API

```typescript
// 恢复元素数组
export const restoreElements = <T extends ExcalidrawElement>(
  targetElements: readonly T[] | undefined | null,
  existingElements: Readonly<ElementsMapOrArray> | null | undefined,
  opts?: {
    refreshDimensions?: boolean;
    repairBindings?: boolean;
    deleteInvisibleElements?: boolean;
  },
): OrderedExcalidrawElement[]

// 恢复应用状态
export const restoreAppState = (
  appState: ImportedDataState["appState"],
  localAppState: Partial<AppState> | null | undefined,
): RestoredAppState

// 恢复单个元素
export const restoreElement = (
  element: ExcalidrawElement,
  targetElementsMap: Readonly<ElementsMap>,
  existingElementsMap: Readonly<ElementsMap> | null | undefined,
  opts?: { deleteInvisibleElements?: boolean },
): ExcalidrawElement | null

// 恢复库项目
export const restoreLibraryItems = (
  libraryItems: ImportedDataState["libraryItems"],
  defaultStatus: LibraryItem["status"],
): LibraryItems
```

---

## 6. 文件加载 API

```typescript
// 从 Blob 加载场景
export const loadFromBlob = async (
  blob: Blob,
  localAppState: AppState | null,
  localElements: readonly ExcalidrawElement[] | null,
  fileHandle?: FileSystemHandle | null,
): Promise<{
  elements: OrderedExcalidrawElement[];
  appState: RestoredAppState;
  files: BinaryFiles;
}>

// 从 Blob 加载场景或库
export const loadSceneOrLibraryFromBlob = async (
  blob: Blob | File,
  localAppState: AppState | null,
  localElements: readonly ExcalidrawElement[] | null,
  fileHandle?: FileSystemHandle | null,
): Promise<{
  type: "application/json" | "application/vnd.excalidraw+json" | "application/vnd.excalidrawlib+json";
  data: any;
}>

// 从 Blob 加载库
export const loadLibraryFromBlob = async (
  blob: Blob,
  defaultStatus?: "unpublished" | "published",
): Promise<LibraryItems>

// 获取 Data URL
export const getDataURL = async (file: Blob | File): Promise<DataURL>
```

---

## 7. 序列化 API

```typescript
// 序列化为 JSON
export const serializeAsJSON = (
  elements: readonly ExcalidrawElement[],
  appState: Partial<AppState>,
  files: BinaryFiles,
  type: "local" | "database",
): string

// 序列化库为 JSON
export const serializeLibraryAsJSON = (libraryItems: LibraryItems): string
```

---

## 8. 库操作 API

```typescript
class Library {
  // 更新库（主要公共 API）
  updateLibrary = async ({
    libraryItems,      // 库项目源
    merge = false,     // 是否合并现有
    prompt = false,    // 是否显示确认对话框
    openLibraryMenu = false,  // 是否打开库菜单
    defaultStatus = "unpublished",
  }): Promise<LibraryItems>

  // 设置库
  setLibrary = (
    libraryItems: LibraryItems | Promise<LibraryItems> | ((latest: LibraryItems) => LibraryItems | Promise<LibraryItems>)
  ): Promise<LibraryItems>

  // 获取最新库
  getLatestLibrary = (): Promise<LibraryItems>

  // 重置库
  resetLibrary = (): Promise<LibraryItems>

  // 销毁
  destroy = (): void
}

// 合并库项目
export const mergeLibraryItems = (
  localItems: LibraryItems,
  otherItems: LibraryItems,
): LibraryItems

// 获取库项目哈希
export const getLibraryItemsHash = (items: LibraryItems): string
```

---

## 9. Action 注册 API

### Action 接口

```typescript
export interface Action<TData = any> {
  name: ActionName;
  label: string | ((elements, appState, app) => string);
  keywords?: string[];
  icon?: React.ReactNode | ((appState, elements) => React.ReactNode);
  PanelComponent?: React.FC<PanelComponentProps>;
  perform: (
    elements,
    appState,
    formData,
    app,
  ) => ActionResult | Promise<ActionResult>;
  keyPriority?: number;
  keyTest?: (event, appState, elements, app) => boolean;
  predicate?: (elements, appState, appProps, app) => boolean;
  checked?: (appState) => boolean;
  trackEvent?: false | { category: string; action?: string };
  viewMode?: boolean;
}
```

### 已导出的 Actions

| Action                            | 描述           |
| --------------------------------- | -------------- |
| `actionDeleteSelected`            | 删除选中元素   |
| `actionBringForward`              | 上移一层       |
| `actionBringToFront`              | 移到最前       |
| `actionSendBackward`              | 下移一层       |
| `actionSendToBack`                | 移到最后       |
| `actionSelectAll`                 | 全选           |
| `actionDuplicateSelection`        | 复制选中       |
| `actionChangeStrokeColor`         | 修改描边颜色   |
| `actionChangeBackgroundColor`     | 修改背景颜色   |
| `actionChangeStrokeWidth`         | 修改描边宽度   |
| `actionChangeFillStyle`           | 修改填充样式   |
| `actionChangeSloppiness`          | 修改粗糙度     |
| `actionChangeOpacity`             | 修改透明度     |
| `actionChangeFontSize`            | 修改字体大小   |
| `actionChangeFontFamily`          | 修改字体       |
| `actionChangeTextAlign`           | 修改文本对齐   |
| `actionChangeVerticalAlign`       | 修改垂直对齐   |
| `actionChangeArrowProperties`     | 修改箭头属性   |
| `actionChangeViewBackgroundColor` | 修改画布背景色 |
| `actionClearCanvas`               | 清空画布       |
| `actionZoomIn`                    | 放大           |
| `actionZoomOut`                   | 缩小           |
| `actionResetZoom`                 | 重置缩放       |
| `actionZoomToFit`                 | 适应画布       |
| `actionToggleTheme`               | 切换主题       |
| `actionGroup`                     | 组合           |
| `actionUngroup`                   | 取消组合       |
| `actionAlignTop`                  | 顶部对齐       |
| `actionAlignBottom`               | 底部对齐       |
| `actionAlignLeft`                 | 左对齐         |
| `actionAlignRight`                | 右对齐         |
| `actionAlignVerticallyCentered`   | 垂直居中       |
| `actionAlignHorizontallyCentered` | 水平居中       |
| `distributeHorizontally`          | 水平分布       |
| `distributeVertically`            | 垂直分布       |
| `actionFlipHorizontal`            | 水平翻转       |
| `actionFlipVertical`              | 垂直翻转       |
| `actionCopy`                      | 复制           |
| `actionCut`                       | 剪切           |
| `actionCopyAsPng`                 | 复制为 PNG     |
| `actionCopyAsSvg`                 | 复制为 SVG     |
| `copyText`                        | 复制文本       |
| `actionToggleGridMode`            | 切换网格模式   |
| `actionToggleZenMode`             | 切换禅模式     |
| `actionToggleObjectsSnapMode`     | 切换对象吸附   |
| `actionToggleStats`               | 切换统计       |
| `actionUnbindText`                | 解绑文本       |
| `actionBindText`                  | 绑定文本       |
| `actionLink`                      | 链接           |
| `actionToggleElementLock`         | 切换元素锁定   |
| `actionToggleLinearEditor`        | 切换线性编辑器 |
| `actionToggleSearchMenu`          | 切换搜索菜单   |
| `actionToggleCropEditor`          | 切换裁剪编辑器 |

---

## 10. 主要类型定义

### 10.1 元素类型

```typescript
// 基础元素类型
export type ExcalidrawElement =
  | ExcalidrawRectangleElement
  | ExcalidrawDiamondElement
  | ExcalidrawEllipseElement
  | ExcalidrawTextElement
  | ExcalidrawFreeDrawElement
  | ExcalidrawLinearElement
  | ExcalidrawImageElement
  | ExcalidrawFrameElement
  | ExcalidrawMagicFrameElement
  | ExcalidrawEmbeddableElement
  | ExcalidrawIframeElement;

// 工具类型
export type ToolType =
  | "selection"
  | "lasso"
  | "rectangle"
  | "diamond"
  | "ellipse"
  | "arrow"
  | "line"
  | "freedraw"
  | "text"
  | "image"
  | "eraser"
  | "hand"
  | "frame"
  | "magicframe"
  | "embeddable"
  | "laser";
```

### 10.2 应用状态 (AppState)

```typescript
export interface AppState {
  // 视图状态
  zoom: Zoom;
  scrollX: number;
  scrollY: number;
  width: number;
  height: number;
  offsetTop: number;
  offsetLeft: number;

  // 主题
  theme: Theme;
  viewBackgroundColor: string;

  // 工具
  activeTool: ActiveTool;
  preferredSelectionTool: { type: "selection" | "lasso"; initialized: boolean };

  // 选择状态
  selectedElementIds: Readonly<{ [id: string]: true }>;
  selectedGroupIds: { [groupId: string]: boolean };
  editingGroupId: GroupId | null;

  // 模式
  viewModeEnabled: boolean;
  zenModeEnabled: boolean;
  gridModeEnabled: boolean;

  // 网格
  gridSize: number;
  gridStep: number;

  // 当前样式
  currentItemStrokeColor: string;
  currentItemBackgroundColor: string;
  currentItemFillStyle: FillStyle;
  currentItemStrokeWidth: number;
  currentItemStrokeStyle: StrokeStyle;
  currentItemRoughness: number;
  currentItemOpacity: number;
  currentItemFontFamily: FontFamilyValues;
  currentItemFontSize: number;
  currentItemTextAlign: TextAlign;
  currentItemRoundness: StrokeRoundness;

  // UI 状态
  openMenu: "canvas" | null;
  openPopup: string | null;
  openSidebar: { name: SidebarName; tab?: SidebarTabName } | null;
  openDialog: { name: string } | null;

  // 协作
  collaborators: Map<SocketId, Collaborator>;
  userToFollow: UserToFollow | null;
  followedBy: Set<SocketId>;

  // 其他
  isCollaborating: boolean;
  isLoading: boolean;
  errorMessage: React.ReactNode;
  toast: { message: string; closable?: boolean; duration?: number } | null;
}
```

---

## 11. 使用示例

### 11.1 基本使用

```jsx
import { Excalidraw } from "@excalidraw/excalidraw";
import "@excalidraw/excalidraw/index.css";

function App() {
  const [excalidrawAPI, setExcalidrawAPI] = useState(null);

  return (
    <div style={{ height: "500px" }}>
      <Excalidraw
        excalidrawAPI={(api) => setExcalidrawAPI(api)}
        initialData={{
          elements: [],
          appState: { viewBackgroundColor: "#ffffff" },
        }}
        onChange={(elements, appState, files) => {
          console.log("Scene changed:", elements);
        }}
        UIOptions={{
          canvasActions: {
            loadScene: true,
            saveToActiveFile: true,
            export: { saveFileToDisk: true },
          },
        }}
      />
    </div>
  );
}
```

### 11.2 编程添加元素

```javascript
import { convertToExcalidrawElements } from "@excalidraw/excalidraw";

// 方式1: 使用 updateScene 直接添加元素对象
excalidrawAPI.updateScene({
  elements: [
    ...excalidrawAPI.getSceneElements(),
    {
      type: "rectangle",
      id: "rect-1",
      x: 100,
      y: 100,
      width: 200,
      height: 150,
      strokeColor: "#000000",
      backgroundColor: "transparent",
    },
  ],
});

// 方式2: 使用 convertToExcalidrawElements
const newElements = convertToExcalidrawElements([
  { type: "rectangle", x: 100, y: 100, width: 200, height: 150 },
  { type: "text", x: 150, y: 200, text: "Hello" },
]);
excalidrawAPI.updateScene({
  elements: [...excalidrawAPI.getSceneElements(), ...newElements],
});
```

### 11.3 导出画布

```javascript
import { exportToBlob, exportToSvg } from "@excalidraw/excalidraw";

// 导出为 PNG
const blob = await exportToBlob({
  elements: excalidrawAPI.getSceneElements(),
  appState: { ...excalidrawAPI.getAppState(), exportBackground: true },
  files: excalidrawAPI.getFiles(),
  mimeType: "image/png",
});
const url = URL.createObjectURL(blob);

// 导出为 SVG
const svg = await exportToSvg({
  elements: excalidrawAPI.getSceneElements(),
  appState: excalidrawAPI.getAppState(),
  files: excalidrawAPI.getFiles(),
});
document.body.appendChild(svg);
```

### 11.4 加载场景

```javascript
import {
  loadFromBlob,
  restoreElements,
  restoreAppState,
} from "@excalidraw/excalidraw";

// 从文件加载
const file = await loadFromBlob(blob, null, null);
excalidrawAPI.updateScene({
  elements: file.elements,
  appState: file.appState,
  files: file.files,
});

// 从 JSON 字符串加载
const data = JSON.parse(jsonString);
const restoredElements = restoreElements(data.elements, null);
const restoredAppState = restoreAppState(data.appState, null);
excalidrawAPI.updateScene({
  elements: restoredElements,
  appState: restoredAppState,
  files: data.files || {},
});
```

### 11.5 修改元素属性

```javascript
// 获取当前元素
const elements = excalidrawAPI.getSceneElements();
const element = elements.find((el) => el.id === "element-id");

if (element) {
  // 创建更新后的元素
  const updatedElement = {
    ...element,
    strokeColor: "#ff0000",
    backgroundColor: "#00ff00",
  };

  // 更新场景
  excalidrawAPI.updateScene({
    elements: elements.map((el) =>
      el.id === element.id ? updatedElement : el,
    ),
  });
}
```

### 11.6 删除元素

```javascript
const elements = excalidrawAPI.getSceneElements();

// 删除指定元素
excalidrawAPI.updateScene({
  elements: elements.filter((el) => el.id !== "element-to-delete"),
});

// 删除所有选中元素
const selectedIds = Object.keys(excalidrawAPI.getAppState().selectedElementIds);
excalidrawAPI.updateScene({
  elements: elements.filter((el) => !selectedIds.includes(el.id)),
});
```

### 11.7 设置视图

```javascript
// 滚动到指定元素
excalidrawAPI.scrollToContent("element-id", {
  fitToContent: true,
  animate: true,
  duration: 500,
});

// 设置当前工具
excalidrawAPI.setActiveTool({ type: "rectangle" });

// 显示 Toast
excalidrawAPI.setToast({
  message: "操作成功！",
  closable: true,
  duration: 3000,
});
```

---

## 12. 常量导出

```typescript
// 字体
export { FONT_FAMILY } from "@excalidraw/common";

// 主题
export { THEME } from "@excalidraw/common";

// MIME 类型
export { MIME_TYPES } from "@excalidraw/common";

// 圆角
export { ROUNDNESS } from "@excalidraw/common";

// 激光笔颜色
export { DEFAULT_LASER_COLOR } from "@excalidraw/common";

// 用户状态
export { UserIdleState } from "@excalidraw/common";

// 坐标转换
export {
  sceneCoordsToViewportCoords,
  viewportCoordsToSceneCoords,
} from "@excalidraw/common";
```

---

## 13. 子组件导出

```typescript
// 侧边栏
export { Sidebar } from "./components/Sidebar/Sidebar";

// 按钮
export { Button } from "./components/Button";

// 页脚
export { Footer } from "./components/Footer";

// 主菜单
export { MainMenu } from "./components/main-menu/MainMenu";

// 欢迎屏幕
export { WelcomeScreen } from "./components/welcome-screen/WelcomeScreen";

// 协作触发器
export { LiveCollaborationTrigger } from "./components/LiveCollaborationTrigger";

// 统计
export { Stats } from "./components/Stats";

// 默认侧边栏
export { DefaultSidebar } from "./components/DefaultSidebar";

// TDD 对话框
export {
  TTDDialog,
  TTDDialogTrigger,
  TTDStreamFetch,
} from "./components/TTDDialog";

// 命令面板
export { CommandPalette } from "./components/CommandPalette/CommandPalette";

// 图表转代码插件
export { DiagramToCodePlugin } from "./components/DiagramToCodePlugin";
```

---

> 文档生成时间: 2026-02-12 项目版本: @excalidraw/excalidraw 0.18.0
