## 屏幕取词翻译 MVP

在 Windows 上框选屏幕区域，调用多模态 OCR（/chat/completions），再用大模型翻译，结果以置顶浮窗 1:1 贴合选区展示。支持全局热键、透明度调节、Prompt/语言自定义。

### 目录结构
```
ocr_overlay_app/
  README.md
  requirements.txt
  .env.example
  src/
    main.py
    app/
      __init__.py
      config.py
      screenshot.py
      overlay.py
      ocr_client.py
      translate_client.py
      orchestrator.py
      ui.py
      utils.py
```

### 环境与运行
1) Python 3.10+，安装依赖：
   ```
   cd ocr_overlay_app
   python -m venv .venv
   .venv\Scripts\activate  # PowerShell
   pip install -r requirements.txt
   ```
2) 复制 `env.example` 为 `.env`，填好：
   - `DEEPSEEK_API_KEY`：SiliconFlow/DeepSeek 兼容 Key
   - `OCR_ENDPOINT` / `TRANSLATE_ENDPOINT`：默认 `https://api.siliconflow.cn/v1/chat/completions`
   - `OCR_MODEL`：如 `deepseek-ai/DeepSeek-OCR` 或 Qwen 系列多模态模型
   - `TRANSLATE_MODEL`：如 `deepseek-ai/DeepSeek-V3.2`
   - `TARGET_LANG`：翻译目标，默认 `zh`
3) 运行：
   ```
   python -m src.main
   ```

### 使用说明
- 点击“选择区域识别”或按全局热键 `Ctrl+Alt+Shift+S` 开始框选；ESC 可取消。
- 语言 & Prompt：主界面可设置 OCR 语言、翻译目标、OCR/翻译 Prompt 模板（支持占位 `{lang}`、`{target}`、`{source}`）。
- 结果浮窗：位置/大小与选区 1:1 对齐，自动缩放字体以适配；支持透明度滑条（默认 50%）和关闭按钮。
- 全局置顶：控制窗与结果窗均为置顶窗口。

### 关键实现
- `screenshot.py`：全屏选择层，支持 ESC 取消，DPI/多屏坐标纠正，mss 截图。
- `overlay.py`：结果浮窗 1:1 贴合选区，动态字体，置顶与透明度，可关闭。
- `ui.py`：主控窗，语言/Prompt 配置，后台线程调用，热键监听（keyboard 库）。
- `ocr_client.py`：多模态 /chat/completions OCR（image_url base64）。
- `translate_client.py`：文本翻译。
- `config.py`：环境加载与端点归一化，Prompt 模板占位。

### 提示
- 若热键无效，检查是否有权限或热键冲突；可在 `ui.py` 修改组合键。
- 若截图偏移，确认未缩放异常；已启用 DPI 纠正，如有多屏特殊缩放需另行适配。
- 接口格式以 OpenAI 兼容为例，若你的服务返回格式不同，请调整 `ocr_client.py` 与 `translate_client.py` 的解析逻辑。

