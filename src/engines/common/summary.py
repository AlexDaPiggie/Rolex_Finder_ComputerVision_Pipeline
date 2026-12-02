MIN_TOP = 0.35
MIN_GAP = 0.08
MATCHED_NOTE = "The top result is the strongest match among known catalog variants, not a guaranteed exact reference"
CLOSEST_NOTE = "The exact variant may not be in the catalog; these are the closest known matches"

def variant_status (top: float, second: float) -> tuple[str, str]:
    '''
    One rule for "matched" vs "closest": the top score must reach MIN_TOP and lead the second by MIN_GAP.
    '''
    if top < MIN_TOP or top - second < MIN_GAP:
        return "closest_known_matches", CLOSEST_NOTE
    return "matched_known_variant", MATCHED_NOTE

def format_references (candidate: dict[str, object]): 
    '''
    This function is to format the reference ids, connecting them by commas
    '''
    references = candidate.get ("reference_examples")
    return ", ".join (str(reference) for reference in references)

def format_model_name (result: dict[str, object]):
    '''
    This function is to format the summary output. Title the model name and replace underscore by highphen. The formatted paragraph has nothing much to say, the code speaks for itself alrd.
    '''
    model_name = str(result.get ("predicted_class")).replace ('_', '-').title()
    return model_name