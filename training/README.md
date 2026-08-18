# Training

## Status: Not applicable to the current submission

The current Drift-Sense solution is a **classical computer-vision localization system** based on multi-scale normalized cross-correlation. No trainable deep-learning model is required for this implementation.

Therefore:

- no `.pt`, `.onnx`, or `.h5` model weights are included;
- no training notebook is required;
- the inference pipeline is fully reproducible from the source code and `requirements.txt`.

If a future version introduces a DL model, place the reproducible training script/notebook here and include the resulting weights in the final submission.
