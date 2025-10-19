import html
from langchain_core.documents import Document


class DocumentDisplay:
    def __init__(self, document: Document, max_content_height: int = 400, metadata_expanded: bool = False):
        self.document = document
        self.max_content_height = max_content_height
        self.metadata_expanded = metadata_expanded

    def _repr_html_(self):
        doc = self.document

        doc_id = getattr(doc, 'id', None)

        id_html = ''
        if doc_id is not None:
            id_html = f'''
            <div style="
                margin-bottom: 10px;
                padding: 8px 10px;
                background-color: var(--jp-layout-color1, #f0f0f0);
                border-left: 3px solid #007acc;
                border-radius: 3px;
            ">
                <strong style="color: #007acc; font-size: 0.9em;">ID:</strong>
                <code style="
                    background-color: var(--jp-layout-color2, #e0e0e0);
                    color: var(--jp-content-font-color1, #000);
                    padding: 2px 5px;
                    border-radius: 2px;
                    font-size: 0.85em;
                ">{html.escape(str(doc_id))}</code>
            </div>
            '''

        metadata_items = []
        if doc.metadata:
            for key, value in doc.metadata.items():
                escaped_key = html.escape(str(key))
                escaped_value = html.escape(str(value))
                metadata_items.append(f'''
                <div style="
                    display: flex;
                    gap: 8px;
                    padding: 4px 0;
                    border-bottom: 1px solid var(--jp-border-color2, #e0e0e0);
                    line-height: 1.4;
                ">
                    <span style="
                        font-weight: 600;
                        color: var(--jp-content-font-color2, #666);
                        min-width: 100px;
                        flex-shrink: 0;
                        font-size: 0.9em;
                    ">{escaped_key}:</span>
                    <span style="
                        color: var(--jp-content-font-color1, #000);
                        word-break: break-word;
                        font-size: 0.9em;
                    ">{escaped_value}</span>
                </div>
                ''')

        metadata_html = ''
        if metadata_items:
            metadata_count = len(metadata_items)
            open_attr = ' open' if self.metadata_expanded else ''
            metadata_html = f'''
            <details{open_attr} style="
                margin-bottom: 12px;
                padding: 10px;
                background-color: var(--jp-layout-color1, #f8f8f8);
                border: 1px solid var(--jp-border-color1, #ddd);
                border-radius: 4px;
            ">
                <summary style="
                    cursor: pointer;
                    font-weight: 600;
                    color: var(--jp-content-font-color1, #333);
                    font-size: 0.95em;
                    list-style: none;
                    display: flex;
                    align-items: center;
                    gap: 6px;
                    user-select: none;
                    outline: none;
                ">
                    <span style="
                        display: inline-block;
                        transition: transform 0.2s;
                    ">▶</span>
                    <span>Metadata ({metadata_count})</span>
                </summary>
                <div style="font-size: 0.85em; margin-top: 8px;">
                    {''.join(metadata_items)}
                </div>
            </details>
            <style>
                details[open] > summary > span:first-child {{
                    transform: rotate(90deg);
                }}
            </style>
            '''

        escaped_content = html.escape(doc.page_content)

        content_html = f'''
        <div style="margin-bottom: 0;">
            <h4 style="
                margin: 0 0 8px 0;
                color: var(--jp-content-font-color1, #333);
                font-size: 0.95em;
            ">Content</h4>
            <div style="
                padding: 10px;
                background-color: var(--jp-layout-color2, #f8f8f8);
                border: 1px solid var(--jp-border-color1, #ddd);
                border-radius: 4px;
                max-height: {self.max_content_height}px;
                overflow-y: auto;
                font-family: var(--jp-code-font-family, monospace);
                font-size: 0.85em;
                line-height: 1.5;
                white-space: pre-wrap;
                word-wrap: break-word;
                color: var(--jp-content-font-color1, #000);
            ">{escaped_content}</div>
        </div>
        '''

        return f'''
        <div style="
            font-family: var(--jp-ui-font-family, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif);
            border: 1px solid #007acc;
            border-radius: 6px;
            padding: 12px;
            margin: 8px 0;
            background-color: var(--jp-layout-color0, white);
            box-shadow: 0 1px 3px rgba(0,0,0,0.08);
        ">
            {id_html}
            {metadata_html}
            {content_html}
        </div>
        '''
