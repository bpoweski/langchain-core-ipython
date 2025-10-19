# langchain-core-ipython

IPython/Jupyter display integration for LangChain documents with an interactive viewer.

## Features

- 🎨 **Beautiful HTML rendering** of LangChain `Document` objects in Jupyter notebooks
- 🔍 **Interactive document viewer** with navigation for lists of documents
- ⌨️ **Keyboard shortcuts** for quick navigation (← →)
- 📊 **Collapsible metadata** display with automatic counting
- 🏷️ **Special badge display** for documents marked as rules
- 📜 **Scrollable content** areas for long documents
- 🎯 **Jump to document** functionality for large collections

## Installation

```bash
pip install langchain-core-ipython
```

Or with [uv](https://github.com/astral-sh/uv):

```bash
uv add langchain-core-ipython
```

## Quick Start

```python
from langchain_core.documents import Document
from langchain_core_ipython import register_document_display

register_document_display()

documents = [
    Document(
        page_content="First document content",
        metadata={"source": "doc1.txt"}
    ),
    Document(
        page_content="Second document content",
        metadata={"source": "doc2.txt"}
    )
]

documents
```

That's it! Simply evaluating a list of documents in a cell will now display an interactive viewer.

## Usage

### Automatic Display

After calling `register_document_display()`, both individual documents and lists of documents will automatically display with rich formatting when evaluated in a Jupyter cell:

```python
doc = Document(
    page_content="Hello world",
    metadata={"author": "Alice"}
)
doc
```

### Customization Options

You can customize the default viewer behavior:

```python
from langchain_core_ipython import register_document_display

register_document_display(
    list_viewer_height=600,
    metadata_expanded=True
)
```

Parameters:

- `list_viewer_height` (int, default=400): Height of the document content area in pixels
- `metadata_expanded` (bool, default=False): Whether metadata sections are expanded by default

### Direct Viewer Usage

For more control, use the viewer classes directly:

```python
from langchain_core_ipython import DocumentViewer, DocumentListDisplay
from IPython.display import display

documents = [...]

display(DocumentListDisplay(documents, height=500, metadata_expanded=True))

viewer = DocumentViewer(documents, height=300, metadata_expanded=False)
viewer.show()
```

## Features in Detail

### Document Display

Individual documents show:

- **ID field** (if present) with prominent styling
- **Metadata** in a collapsible section with count indicator
- **Content** in a scrollable area with monospace font

### List Viewer

When displaying lists of documents:

- **Previous/Next buttons** for navigation
- **Index display** showing current position and total count
- **Jump to document** input for quick navigation to any document
- **Keyboard shortcuts**: Use ← and → arrow keys to navigate
- **Rule badges**: Documents with `metadata={"rule": "true"}` show a special RULE badge

### Special Features

#### Rule Documents

Documents marked as rules display a special badge:

```python
Document(
    page_content="Important rule content",
    metadata={"rule": "true"}
)
```

#### Documents with IDs

Documents with ID fields show them prominently:

```python
Document(
    page_content="Content here",
    metadata={"source": "file.txt"},
    id="doc-001"
)
```

## Development

### Setup

Clone the repository and install dependencies with development extras:

```bash
git clone https://github.com/bpoweski/langchain-core-ipython.git
cd langchain-core-ipython
uv sync --all-extras
```

### Running the Demo

Check out `demo.ipynb` for comprehensive examples:

```bash
jupyter notebook demo.ipynb
```

## Requirements

- Python >= 3.12
- langchain-core >= 1.0.0a0
- ipython >= 8.0.0
- ipywidgets >= 8.1.7

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Author

Benjamin Poweski
