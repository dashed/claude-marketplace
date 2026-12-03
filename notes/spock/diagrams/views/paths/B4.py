"""B4 canonical view: writer_pc[w], Access or Advance."""


def state(v):
    return dict(v["writer_pc"])["w"]
