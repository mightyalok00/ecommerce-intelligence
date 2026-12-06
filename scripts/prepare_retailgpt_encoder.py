"""Explicit opt-in download of pinned public pretrained weights; no training."""
from app.retailgpt_rag import MODEL, MODEL_REVISION


def main():
    from sentence_transformers import SentenceTransformer
    SentenceTransformer(MODEL, revision=MODEL_REVISION, device="cpu", trust_remote_code=False)
    print("RETAILGPT_ENCODER_CACHED")


if __name__ == "__main__":
    main()
