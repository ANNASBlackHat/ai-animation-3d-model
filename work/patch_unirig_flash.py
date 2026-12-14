import pathlib
p = pathlib.Path("/content/UniRig/src/model/unirig_skin.py")
t = p.read_text()
t = t.replace("from flash_attn.modules.mha import MHA",
              "try:\n    from flash_attn.modules.mha import MHA\nexcept Exception:\n    MHA = None")
t = t.replace("self.attention = MHA(embed_dim=feat_dim, num_heads=num_heads, cross_attn=True)",
              "self.attention = MHA(embed_dim=feat_dim, num_heads=num_heads, cross_attn=True) if MHA is not None else nn.MultiheadAttention(embed_dim=feat_dim, num_heads=num_heads, batch_first=True)")
old_fwd = "attn_output = self.attention(q, x_kv=kv)"
new_fwd = "attn_output = self.attention(q, x_kv=kv) if MHA is not None else self.attention(q, kv, kv)[0]"
assert old_fwd in t
t = t.replace(old_fwd, new_fwd)
p.write_text(t)
print("patched unirig_skin.py flash_attn guard")
