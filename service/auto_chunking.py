import re
from settings import semantic_chunk
from semantic_text_splitter import HuggingFaceTextSplitter
from tokenizers import Tokenizer

class Overlay:
    def overlay(self, var_txt, set_over=3, set_char = 1000):
        if semantic_chunk != "True":
            var_txt = re.sub("[\n\t]", " ", var_txt)
            var_txt = re.sub("[ ]+", " ", var_txt)
            var_txt_d = var_txt
            var_txt = var_txt.split(' ')
            var_txt_p = len(var_txt)
            if len(var_txt_d) < set_char:
                return [' '.join(var_txt)]
            else:
                var_txt_p_l = [len(g) for g in var_txt]
                var_txt_spl = []
                var_txt_temp = 0
                for ind, g in enumerate(var_txt_p_l):
                    if var_txt_spl:
                        var_txt_temp = len(' '.join(var_txt[var_txt_spl[-1] : ind]))
                    else:
                        var_txt_temp = len(' '.join(var_txt[:ind]))
                    if var_txt_temp > set_char:
                        var_txt_spl.append(ind)
                        var_txt_temp = 0
                var_pl = len(var_txt_spl)
                if var_pl == 1:
                    return [' '.join(var_txt[:var_txt_spl[0]]), ' '.join(var_txt[var_txt_spl[0] - set_over:])]
                else:
                    res = []
                    for ind, g in enumerate(var_txt_spl):
                        if ind+1 == len(var_txt_spl):
                            res.append(' '.join(var_txt[var_txt_spl[ind - 1] - set_over: var_txt_spl[ind]]))
                            res.append(' '.join(var_txt[var_txt_spl[ind] - set_over:]))
                        elif ind == 0:
                            res.append(' '.join(var_txt[:var_txt_spl[0]]))
                        else:
                            res.append(' '.join(var_txt[var_txt_spl[ind - 1] - set_over: var_txt_spl[ind]]))
        else:
            max_tokens = 200
            tokenizer = Tokenizer.from_pretrained("firqaaa/indo-sentence-bert-base")
            splitter = HuggingFaceTextSplitter(tokenizer, trim_chunks=False)
            res = splitter.chunks(var_txt, max_tokens)
        
        return res
