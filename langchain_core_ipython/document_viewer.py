import ipywidgets as widgets
from IPython.display import display, clear_output, HTML
from langchain_core.documents import Document
from typing import List

from .document_display import DocumentDisplay


class DocumentListDisplay:
    def __init__(self, documents: List[Document], height: int = 400, metadata_expanded: bool = False):
        self.documents = documents
        self.height = height
        self.metadata_expanded = metadata_expanded

    def _ipython_display_(self):
        viewer = DocumentViewer(self.documents, height=self.height, metadata_expanded=self.metadata_expanded)
        viewer.show()


class DocumentViewer:
    def __init__(self, documents: List[Document], height: int = 400, metadata_expanded: bool = False):
        self.documents = documents
        self.height = height
        self.metadata_expanded = metadata_expanded
        self.current_index = 0

        self.output = widgets.Output()

        self.prev_button = widgets.Button(
            description='◀ Previous',
            button_style='info',
            tooltip='Previous document (Left Arrow)',
            layout=widgets.Layout(width='120px')
        )
        self.next_button = widgets.Button(
            description='Next ▶',
            button_style='info',
            tooltip='Next document (Right Arrow)',
            layout=widgets.Layout(width='120px')
        )

        self.index_label = widgets.HTML(
            value=self._get_index_html()
        )

        self.jump_input = widgets.BoundedIntText(
            value=self.current_index + 1,
            min=1,
            max=len(self.documents),
            step=1,
            description='Go to:',
            style={'description_width': '50px'},
            layout=widgets.Layout(width='150px')
        )

        self.prev_button.on_click(self._on_prev_clicked)
        self.next_button.on_click(self._on_next_clicked)
        self.jump_input.observe(self._on_jump_changed, names='value')

        button_box = widgets.HBox([
            self.prev_button,
            self.index_label,
            self.next_button,
            self.jump_input
        ], layout=widgets.Layout(justify_content='space-between', padding='10px'))

        keyboard_hint = widgets.HTML(
            value='<div style="color: #b0b0b0; font-size: 11px; padding: 5px; text-align: center;">💡 Tip: Use Left/Right arrow keys to navigate</div>'
        )

        self.container = widgets.VBox([button_box, keyboard_hint, self.output])

        self._register_keyboard_handler()
        self._update_display()

    def _get_index_html(self):
        doc = self.documents[self.current_index]
        is_rule = doc.metadata.get('rule', 'false') == 'true'
        rule_badge = '<span style="background-color: #58a6ff; color: #000; padding: 2px 6px; border-radius: 3px; font-size: 10px; margin-left: 5px;">RULE</span>' if is_rule else ''
        return f'<div style="color: #e0e0e0; padding: 0 15px; min-width: 200px; text-align: center;"><b>{self.current_index + 1}</b> of <b>{len(self.documents)}</b> {rule_badge}</div>'

    def _on_prev_clicked(self, b):
        if self.current_index > 0:
            self.current_index -= 1
            self._update_display()

    def _on_next_clicked(self, b):
        if self.current_index < len(self.documents) - 1:
            self.current_index += 1
            self._update_display()

    def _on_jump_changed(self, change):
        new_index = change['new'] - 1
        if 0 <= new_index < len(self.documents):
            self.current_index = new_index
            self._update_display()

    def _register_keyboard_handler(self):
        js_code = """
        <script>
        if (!window.docViewerKeyHandlerRegistered) {
            window.docViewerKeyHandlerRegistered = true;
            document.addEventListener('keydown', function(event) {
                if (event.target.tagName === 'INPUT' || event.target.tagName === 'TEXTAREA') {
                    return;
                }
                if (event.key === 'ArrowLeft') {
                    event.preventDefault();
                    const prevBtn = document.querySelector('button[data-action="prev"]');
                    if (prevBtn) prevBtn.click();
                } else if (event.key === 'ArrowRight') {
                    event.preventDefault();
                    const nextBtn = document.querySelector('button[data-action="next"]');
                    if (nextBtn) nextBtn.click();
                }
            });
        }
        </script>
        """
        with self.output:
            display(HTML(js_code))

    def _update_display(self):
        self.prev_button.disabled = (self.current_index == 0)
        self.next_button.disabled = (self.current_index == len(self.documents) - 1)
        self.index_label.value = self._get_index_html()
        self.jump_input.value = self.current_index + 1

        with self.output:
            clear_output(wait=True)
            display(DocumentDisplay(self.documents[self.current_index], max_content_height=self.height, metadata_expanded=self.metadata_expanded))

    def show(self):
        display(self.container)
