from pathlib import Path

import fitz
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


class DocumentProcessor:
    """
    Responsible for extracting text from documents
    and splitting the text into chunks.
    """

    def __init__(self) -> None:
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
        )

    def process(
        self,
        file_path: str,
        file_type: str,
    ) -> list[Document]:
        """
        Extract and split a document into LangChain Documents.
        """

        if not Path(file_path).is_file():
            raise ValueError("Document file does not exist.")

        if file_type == "pdf":
            documents = self._process_pdf(file_path)

        elif file_type == "txt":
            documents = self._process_txt(file_path)

        else:
            raise ValueError(
                f"Unsupported document type: {file_type}"
            )

        if not documents:
            raise ValueError(
                "No readable content found in the document."
            )

        chunks = self.text_splitter.split_documents(
            documents
        )

        if not chunks:
            raise ValueError(
                "Document could not be split into chunks."
            )

        return chunks

    # ---------------------------------------------------------------
    # PDF
    # ---------------------------------------------------------------

    @staticmethod
    def _process_pdf(
        file_path: str,
    ) -> list[Document]:
        """
        Extract text from a PDF using PyMuPDF.
        """

        pdf = fitz.open(file_path)

        documents: list[Document] = []

        try:
            for page_number, page in enumerate(pdf):
                text = page.get_text("text").strip()

                if not text:
                    continue

                documents.append(
                    Document(
                        page_content=text,
                        metadata={
                            "source": file_path,
                            "page": page_number + 1,
                        },
                    )
                )

        finally:
            pdf.close()

        return documents

    # ---------------------------------------------------------------
    # TXT
    # ---------------------------------------------------------------

    @staticmethod
    def _process_txt(
        file_path: str,
    ) -> list[Document]:
        """
        Read text from a TXT file.
        """

        text = Path(file_path).read_text(
            encoding="utf-8"
        ).strip()

        if not text:
            return []

        return [
            Document(
                page_content=text,
                metadata={
                    "source": file_path,
                },
            )
        ]